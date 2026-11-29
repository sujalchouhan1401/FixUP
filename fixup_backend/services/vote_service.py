import hashlib
import datetime
import logging
from typing import List, Dict, Any, Optional
from database.db import get_db_connection

logger = logging.getLogger(__name__)


def hash_voter_token(token: str) -> str:
    """Hash the anonymous voter token using SHA-256."""
    clean_token = (token or "").strip()
    if not clean_token:
        raise ValueError("Voter token cannot be empty.")
    return hashlib.sha256(clean_token.encode("utf-8")).hexdigest()


def record_vote(complaint_id: str, voter_token: str, db_conn=None) -> Dict[str, Any]:
    """
    Record an upvote for a complaint using an anonymous voter token.
    Enforces uniqueness, disallows voting on rejected/resolved complaints.
    """
    token_hash = hash_voter_token(voter_token)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()

        # 1. Verify complaint existence and status
        cursor.execute(
            "SELECT current_status, predicted_priority FROM Complaints WHERE complaint_id = ?",
            (complaint_id,)
        )
        row = cursor.fetchone()
        if row is None:
            raise KeyError(f"Complaint '{complaint_id}' was not found.")

        current_status = row["current_status"]
        if current_status == "Rejected":
            raise ValueError("Voting is not permitted on rejected complaints.")
        if current_status == "Resolved":
            raise ValueError("Voting is closed because this complaint has already been resolved.")

        # 2. Check if already voted
        cursor.execute(
            "SELECT 1 FROM Votes WHERE complaint_id = ? AND voter_token_hash = ?",
            (complaint_id, token_hash)
        )
        if cursor.fetchone() is not None:
            # Already voted
            cursor.execute("SELECT COUNT(*) FROM Votes WHERE complaint_id = ?", (complaint_id,))
            count = cursor.fetchone()[0]
            return {
                "success": False,
                "already_voted": True,
                "complaint_id": complaint_id,
                "upvotes_count": count,
                "message": "You have already upvoted this complaint."
            }

        # 3. Insert vote
        cursor.execute(
            "INSERT INTO Votes (complaint_id, voter_token_hash, created_at) VALUES (?, ?, ?)",
            (complaint_id, token_hash, now)
        )
        db_conn.commit()

        # 4. Get updated count
        cursor.execute("SELECT COUNT(*) FROM Votes WHERE complaint_id = ?", (complaint_id,))
        count = cursor.fetchone()[0]

        logger.info(f"Recorded upvote for {complaint_id}. Total votes: {count}")
        return {
            "success": True,
            "already_voted": False,
            "complaint_id": complaint_id,
            "upvotes_count": count,
            "has_voted": True,
            "message": "Upvote recorded successfully."
        }
    finally:
        if close_conn:
            db_conn.close()


def remove_vote(complaint_id: str, voter_token: str, db_conn=None) -> Dict[str, Any]:
    """
    Remove an existing upvote for a complaint by the same browser token.
    """
    token_hash = hash_voter_token(voter_token)

    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()

        # Verify complaint exists
        cursor.execute("SELECT current_status FROM Complaints WHERE complaint_id = ?", (complaint_id,))
        row = cursor.fetchone()
        if row is None:
            raise KeyError(f"Complaint '{complaint_id}' was not found.")

        cursor.execute(
            "DELETE FROM Votes WHERE complaint_id = ? AND voter_token_hash = ?",
            (complaint_id, token_hash)
        )
        deleted = cursor.rowcount > 0
        db_conn.commit()

        cursor.execute("SELECT COUNT(*) FROM Votes WHERE complaint_id = ?", (complaint_id,))
        count = cursor.fetchone()[0]

        return {
            "success": True,
            "complaint_id": complaint_id,
            "upvotes_count": count,
            "has_voted": False,
            "message": "Upvote removed." if deleted else "No vote was found to remove."
        }
    finally:
        if close_conn:
            db_conn.close()


def get_community_complaints(
    voter_token: Optional[str] = None,
    category_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    db_conn=None
) -> List[Dict[str, Any]]:
    """
    Retrieve complaints for the Community Complaints section with Smart Priority Ranking:
    - AI-predicted priority class (High, Medium, Low) is NEVER changed.
    - Overall ordering:
        1. High priority group (sorted by upvotes DESC, then created_at ASC)
        2. Medium priority group (sorted by upvotes DESC, then created_at ASC)
        3. Low priority group (sorted by upvotes DESC, then created_at ASC)
    - Dynamically computes community_rank within each priority group.
    - If voter_token is provided, identifies if that browser has voted on each complaint.
    """
    token_hash = hash_voter_token(voter_token) if voter_token else None

    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()

        # Build query
        query = """
            SELECT c.id, c.complaint_id, c.complaint_text, c.predicted_category,
                   c.predicted_priority, c.suggested_department, c.current_status,
                   c.created_at, c.updated_at,
                   COUNT(v.id) AS upvotes_count
            FROM Complaints c
            LEFT JOIN Votes v ON c.complaint_id = v.complaint_id
            WHERE 1=1
        """
        params = []
        if category_filter and category_filter != "ALL":
            query += " AND c.predicted_category = ?"
            params.append(category_filter)

        if status_filter and status_filter != "ALL":
            query += " AND c.current_status = ?"
            params.append(status_filter)

        query += " GROUP BY c.complaint_id"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        # If voter_token provided, find which complaints this user voted on
        user_voted_ids = set()
        if token_hash:
            cursor.execute(
                "SELECT complaint_id FROM Votes WHERE voter_token_hash = ?",
                (token_hash,)
            )
            user_voted_ids = {r["complaint_id"] for r in cursor.fetchall()}

        # Group rows by predicted_priority
        high_group = []
        med_group = []
        low_group = []
        other_group = []

        for r in rows:
            item = {
                "id": r["id"],
                "complaint_id": r["complaint_id"],
                "complaint_text": r["complaint_text"],
                "category": r["predicted_category"],
                "predicted_category": r["predicted_category"],
                "priority": r["predicted_priority"],
                "predicted_priority": r["predicted_priority"],
                "suggested_department": r["suggested_department"],
                "current_status": r["current_status"],
                "submission_date": r["created_at"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
                "upvotes_count": int(r["upvotes_count"]),
                "has_voted": r["complaint_id"] in user_voted_ids
            }

            p = (r["predicted_priority"] or "").strip().capitalize()
            if p == "High":
                high_group.append(item)
            elif p == "Medium":
                med_group.append(item)
            elif p == "Low":
                low_group.append(item)
            else:
                other_group.append(item)

        # Smart Priority Ranking:
        # Within each group: sort by upvotes_count DESC, then created_at ASC (earliest first), then id ASC
        def sort_group(group: List[Dict[str, Any]], group_name: str) -> List[Dict[str, Any]]:
            # Sorting: higher upvotes come first (-upvotes_count), ties broken by earliest date (created_at)
            sorted_items = sorted(
                group,
                key=lambda x: (-x["upvotes_count"], x["created_at"], x["id"])
            )
            # Assign dynamic community_rank within group
            for idx, item in enumerate(sorted_items, start=1):
                item["community_rank"] = idx
                item["priority_group_rank"] = f"#{idx} in {group_name} Priority"
            return sorted_items

        ranked_high = sort_group(high_group, "High")
        ranked_med = sort_group(med_group, "Medium")
        ranked_low = sort_group(low_group, "Low")
        ranked_other = sort_group(other_group, "Other")

        # Global ordering: High Priority Group FIRST, then Medium, then Low
        return ranked_high + ranked_med + ranked_low + ranked_other

    finally:
        if close_conn:
            db_conn.close()
