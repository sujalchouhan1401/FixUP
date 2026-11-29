import logging
from flask import Blueprint, request, jsonify
from services.complaint_service import (
    create_complaint,
    get_complaint_by_id,
    get_all_complaints,
    get_dashboard_summary
)

logger = logging.getLogger(__name__)

complaint_bp = Blueprint("complaints", __name__)


@complaint_bp.route("/api/complaints", methods=["POST"])
def submit_complaint():
    """
    POST /api/complaints
    Submit a complaint without requiring login or user registration.

    Accepts:
    {
        "complaint_text": "The Wi-Fi is not working in the hostel."
    }

    Returns 201:
    {
        "complaint_id": "FIX-YYYYMMDD-XXXX",
        "predicted_category": "...",
        "predicted_priority": "...",
        "suggested_department": "...",
        "current_status": "Submitted",
        "created_at": "..."
    }
    """
    if not request.is_json:
        return jsonify({
            "error": "Invalid Content-Type. Request body must be JSON with 'Content-Type: application/json'."
        }), 400

    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Malformed JSON payload."}), 400

    if "complaint_text" not in data:
        return jsonify({"error": "Missing required field: 'complaint_text'."}), 400

    complaint_text = data.get("complaint_text")
    if not isinstance(complaint_text, str):
        return jsonify({"error": "Field 'complaint_text' must be a string."}), 400

    stripped = complaint_text.strip()
    if not stripped:
        return jsonify({"error": "Field 'complaint_text' cannot be empty or whitespace only."}), 400

    try:
        complaint = create_complaint(stripped)
        return jsonify(complaint), 201
    except Exception as e:
        logger.error(f"Error submitting complaint: {e}", exc_info=True)
        return jsonify({
            "error": "An internal error occurred while saving the complaint."
        }), 500


@complaint_bp.route("/api/complaints/<complaint_id>", methods=["GET"])
def track_complaint(complaint_id):
    """
    GET /api/complaints/<complaint_id>
    Track complaint details and complete status history without login.
    """
    try:
        complaint = get_complaint_by_id(complaint_id)
        if complaint is None:
            return jsonify({
                "error": f"Complaint with ID '{complaint_id}' was not found."
            }), 404

        return jsonify(complaint), 200
    except Exception as e:
        logger.error(f"Error tracking complaint {complaint_id}: {e}", exc_info=True)
        return jsonify({
            "error": "An internal error occurred while retrieving the complaint."
        }), 500


@complaint_bp.route("/api/complaints", methods=["GET"])
def list_complaints():
    """
    GET /api/complaints
    List saved complaints for public history view without exposing sensitive info.
    """
    try:
        complaints = get_all_complaints()
        return jsonify(complaints), 200
    except Exception as e:
        logger.error(f"Error listing complaints: {e}", exc_info=True)
        return jsonify({
            "error": "An internal error occurred while retrieving complaints list."
        }), 500


@complaint_bp.route("/api/dashboard/summary", methods=["GET"])
def dashboard_summary():
    """
    GET /api/dashboard/summary
    Return live aggregated statistics calculated from actual SQLite database records.
    """
    try:
        summary = get_dashboard_summary()
        return jsonify(summary), 200
    except Exception as e:
        logger.error(f"Error generating dashboard summary: {e}", exc_info=True)
        return jsonify({
            "error": "An internal error occurred while computing dashboard metrics."
        }), 500
