import uuid
import datetime
import logging
from database.db import get_db_connection
from services.ml_service import model_service

logger = logging.getLogger(__name__)


def generate_unique_complaint_id(db_conn=None) -> str:
    """
    Generate a human-readable unique tracking ID in format FIX-YYYYMMDD-XXXX.
    Ensures collision avoidance by checking SQLite.
    """
    date_prefix = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")
    close_conn = False

    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()
        for _ in range(100):
            short_token = uuid.uuid4().hex[:4].upper()
            candidate_id = f"FIX-{date_prefix}-{short_token}"
            cursor.execute("SELECT 1 FROM Complaints WHERE complaint_id = ?", (candidate_id,))
            if cursor.fetchone() is None:
                return candidate_id

        # Fallback if 100 random attempts collide
        return f"FIX-{date_prefix}-{uuid.uuid4().hex[:8].upper()}"
    finally:
        if close_conn:
            db_conn.close()


def create_complaint(complaint_text: str, db_conn=None) -> dict:
    """
    1. Validate complaint text.
    2. Call existing ML prediction service.
    3. Predict category and priority using trained models.
    4. Map category to department.
    5. Generate unique complaint tracking ID.
    6. Save complaint and initial status in SQLite.
    7. Return complaint summary.
    """
    cleaned_text = complaint_text.strip()
    if not cleaned_text:
        raise ValueError("Complaint text cannot be empty.")

    # Generate predictions via existing trained ML pipeline
    prediction = model_service.predict(cleaned_text)
    pred_category = prediction["predicted_category"]
    pred_priority = prediction["predicted_priority"]
    suggested_dept = prediction["suggested_department"]

    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        complaint_id = generate_unique_complaint_id(db_conn)
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        initial_status = "Submitted"

        cursor = db_conn.cursor()

        # Insert into Complaints
        cursor.execute(
            """
            INSERT INTO Complaints (
                complaint_id, complaint_text, predicted_category,
                predicted_priority, suggested_department, current_status,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_id, cleaned_text, pred_category,
                pred_priority, suggested_dept, initial_status,
                now, now
            )
        )

        # Insert initial entry into StatusHistory
        cursor.execute(
            """
            INSERT INTO StatusHistory (
                complaint_id, old_status, new_status, remarks, updated_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (complaint_id, None, initial_status, "Initial complaint submission by student", now)
        )

        db_conn.commit()
        logger.info(f"Complaint {complaint_id} saved successfully with status '{initial_status}'.")

        return {
            "complaint_id": complaint_id,
            "complaint_text": cleaned_text,
            "predicted_category": pred_category,
            "predicted_priority": pred_priority,
            "suggested_department": suggested_dept,
            "current_status": initial_status,
            "created_at": now,
            "updated_at": now
        }
    finally:
        if close_conn:
            db_conn.close()


def get_complaint_by_id(complaint_id: str, db_conn=None) -> dict | None:
    """
    Fetch complaint and complete chronologically ordered status history by tracking ID.
    """
    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()
        cursor.execute("SELECT * FROM Complaints WHERE complaint_id = ?", (complaint_id,))
        complaint_row = cursor.fetchone()

        if complaint_row is None:
            return None

        cursor.execute(
            "SELECT id, old_status, new_status, remarks, updated_at FROM StatusHistory WHERE complaint_id = ? ORDER BY id ASC",
            (complaint_id,)
        )
        history_rows = cursor.fetchall()

        history_list = [
            {
                "id": h["id"],
                "old_status": h["old_status"],
                "new_status": h["new_status"],
                "remarks": h["remarks"],
                "updated_at": h["updated_at"]
            }
            for h in history_rows
        ]

        return {
            "complaint_id": complaint_row["complaint_id"],
            "complaint_text": complaint_row["complaint_text"],
            "predicted_category": complaint_row["predicted_category"],
            "predicted_priority": complaint_row["predicted_priority"],
            "suggested_department": complaint_row["suggested_department"],
            "current_status": complaint_row["current_status"],
            "submission_date": complaint_row["created_at"],
            "created_at": complaint_row["created_at"],
            "updated_at": complaint_row["updated_at"],
            "status_history": history_list
        }
    finally:
        if close_conn:
            db_conn.close()


def get_all_complaints(db_conn=None) -> list[dict]:
    """
    Return list of saved complaints for public history view.
    Does not expose sensitive personal information.
    """
    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()
        cursor.execute(
            """
            SELECT complaint_id, predicted_category, predicted_priority,
                   suggested_department, current_status, created_at
            FROM Complaints
            ORDER BY id DESC
            """
        )
        rows = cursor.fetchall()

        return [
            {
                "complaint_id": r["complaint_id"],
                "category": r["predicted_category"],
                "predicted_category": r["predicted_category"],
                "priority": r["predicted_priority"],
                "predicted_priority": r["predicted_priority"],
                "suggested_department": r["suggested_department"],
                "current_status": r["current_status"],
                "submission_date": r["created_at"],
                "created_at": r["created_at"]
            }
            for r in rows
        ]
    finally:
        if close_conn:
            db_conn.close()


def get_dashboard_summary(db_conn=None) -> dict:
    """
    Calculate real-time aggregated metrics from live SQLite database records.
    """
    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()

        # Total complaints
        cursor.execute("SELECT COUNT(*) FROM Complaints")
        total_complaints = cursor.fetchone()[0]

        # Pending complaints: Submitted, Under Review, In Progress
        cursor.execute("SELECT COUNT(*) FROM Complaints WHERE current_status IN ('Submitted', 'Under Review', 'In Progress')")
        pending_complaints = cursor.fetchone()[0]

        # Resolved complaints
        cursor.execute("SELECT COUNT(*) FROM Complaints WHERE current_status = 'Resolved'")
        resolved_complaints = cursor.fetchone()[0]

        # Category-wise counts
        cursor.execute(
            """
            SELECT predicted_category, COUNT(*) as count
            FROM Complaints
            GROUP BY predicted_category
            ORDER BY count DESC
            """
        )
        category_counts = {row["predicted_category"]: row["count"] for row in cursor.fetchall()}

        # Priority-wise counts
        cursor.execute(
            """
            SELECT predicted_priority, COUNT(*) as count
            FROM Complaints
            GROUP BY predicted_priority
            ORDER BY count DESC
            """
        )
        priority_counts = {row["predicted_priority"]: row["count"] for row in cursor.fetchall()}

        # Ensure High, Medium, Low are at least represented
        for p in ["High", "Medium", "Low"]:
            if p not in priority_counts:
                priority_counts[p] = 0

        # Recent complaints (last 5)
        cursor.execute(
            """
            SELECT complaint_id, predicted_category, predicted_priority,
                   suggested_department, current_status, created_at
            FROM Complaints
            ORDER BY id DESC
            LIMIT 5
            """
        )
        recent_rows = cursor.fetchall()
        recent_complaints = [
            {
                "complaint_id": r["complaint_id"],
                "category": r["predicted_category"],
                "priority": r["predicted_priority"],
                "suggested_department": r["suggested_department"],
                "current_status": r["current_status"],
                "submission_date": r["created_at"]
            }
            for r in recent_rows
        ]

        return {
            "total_complaints": total_complaints,
            "pending_complaints": pending_complaints,
            "resolved_complaints": resolved_complaints,
            "category_wise_counts": category_counts,
            "priority_wise_counts": priority_counts,
            "recent_complaints": recent_complaints
        }
    finally:
        if close_conn:
            db_conn.close()
