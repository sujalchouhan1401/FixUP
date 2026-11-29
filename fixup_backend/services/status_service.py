import datetime
import logging
from database.db import get_db_connection

logger = logging.getLogger(__name__)

ALLOWED_STATUSES = [
    "Submitted",
    "Under Review",
    "In Progress",
    "Resolved",
    "Rejected"
]


def update_complaint_status(complaint_id: str, new_status: str, remarks: str = "", db_conn=None) -> dict:
    """
    Controlled backend operation to update complaint status and record history.
    AI is strictly forbidden from triggering automatic transitions.
    """
    if new_status not in ALLOWED_STATUSES:
        raise ValueError(
            f"Invalid status '{new_status}'. Allowed values are: {', '.join(ALLOWED_STATUSES)}"
        )

    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()

        # Check complaint existence
        cursor.execute("SELECT current_status FROM Complaints WHERE complaint_id = ?", (complaint_id,))
        row = cursor.fetchone()
        if row is None:
            raise KeyError(f"Complaint with ID '{complaint_id}' not found.")

        old_status = row["current_status"]
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        # Update Complaints table
        cursor.execute(
            """
            UPDATE Complaints
            SET current_status = ?, updated_at = ?
            WHERE complaint_id = ?
            """,
            (new_status, now, complaint_id)
        )

        # Log entry in StatusHistory
        cursor.execute(
            """
            INSERT INTO StatusHistory (
                complaint_id, old_status, new_status, remarks, updated_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (complaint_id, old_status, new_status, remarks or f"Status changed from {old_status} to {new_status}", now)
        )

        db_conn.commit()
        logger.info(f"Status for {complaint_id} updated: '{old_status}' -> '{new_status}'")

        return {
            "complaint_id": complaint_id,
            "old_status": old_status,
            "new_status": new_status,
            "remarks": remarks,
            "updated_at": now
        }
    finally:
        if close_conn:
            db_conn.close()
