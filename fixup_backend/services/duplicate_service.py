import logging
from typing import List, Dict, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from database.db import get_db_connection
from services.ml_service import clean_text

logger = logging.getLogger(__name__)

DEFAULT_SIMILARITY_THRESHOLD = 0.35


def find_similar_complaints(
    complaint_text: str,
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
    exclude_complaint_id: Optional[str] = None,
    limit: int = 5,
    db_conn=None
) -> Dict[str, Any]:
    """
    Find existing complaints similar to complaint_text using TF-IDF and cosine similarity.
    Excludes rejected complaints and optional exclude_complaint_id.
    """
    cleaned_input = clean_text(complaint_text)
    if not cleaned_input:
        return {
            "duplicates_found": False,
            "similar_complaints": [],
            "total_matches": 0
        }

    close_conn = False
    if db_conn is None:
        db_conn = get_db_connection()
        close_conn = True

    try:
        cursor = db_conn.cursor()

        # Query active complaints (exclude 'Rejected')
        query = """
            SELECT c.complaint_id, c.complaint_text, c.predicted_category,
                   c.predicted_priority, c.suggested_department, c.current_status,
                   c.created_at, COUNT(v.id) AS upvotes_count
            FROM Complaints c
            LEFT JOIN Votes v ON c.complaint_id = v.complaint_id
            WHERE c.current_status != 'Rejected'
        """
        params = []
        if exclude_complaint_id:
            query += " AND c.complaint_id != ?"
            params.append(exclude_complaint_id)

        query += " GROUP BY c.complaint_id ORDER BY c.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        if not rows:
            return {
                "duplicates_found": False,
                "similar_complaints": [],
                "total_matches": 0
            }

        # Build corpus for TF-IDF
        existing_texts = [clean_text(r["complaint_text"]) for r in rows]
        all_texts = existing_texts + [cleaned_input]

        try:
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            tfidf_matrix = vectorizer.fit_transform(all_texts)
        except ValueError:
            # Can occur if text has only stop words
            vectorizer = TfidfVectorizer(ngram_range=(1, 1))
            tfidf_matrix = vectorizer.fit_transform(all_texts)

        # Existing complaints are indices 0 to len(rows)-1; input is the last item
        existing_vectors = tfidf_matrix[:-1]
        input_vector = tfidf_matrix[-1:]

        similarities = cosine_similarity(input_vector, existing_vectors)[0]

        matches = []
        for idx, score in enumerate(similarities):
            float_score = float(score)
            if float_score >= threshold:
                r = rows[idx]
                matches.append({
                    "complaint_id": r["complaint_id"],
                    "complaint_text": r["complaint_text"],
                    "predicted_category": r["predicted_category"],
                    "predicted_priority": r["predicted_priority"],
                    "suggested_department": r["suggested_department"],
                    "current_status": r["current_status"],
                    "created_at": r["created_at"],
                    "upvotes_count": int(r["upvotes_count"]),
                    "similarity_score": round(float_score, 2)
                })

        # Sort matches by similarity score descending, then upvotes descending
        matches.sort(key=lambda x: (x["similarity_score"], x["upvotes_count"]), reverse=True)
        top_matches = matches[:limit]

        return {
            "duplicates_found": len(top_matches) > 0,
            "has_duplicates": len(top_matches) > 0,
            "similar_complaints": top_matches,
            "total_matches": len(matches)
        }

    finally:
        if close_conn:
            db_conn.close()
