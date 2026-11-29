import logging
from flask import Blueprint, request, jsonify
from services.clarity_service import check_complaint_clarity
from services.duplicate_service import find_similar_complaints
from services.vote_service import (
    record_vote,
    remove_vote,
    get_community_complaints
)

logger = logging.getLogger(__name__)

community_bp = Blueprint("community", __name__)


def get_request_voter_token() -> str:
    """Helper to extract voter token from header or JSON body or query param."""
    token = request.headers.get("X-Voter-Token")
    if token:
        return token.strip()
    if request.is_json:
        data = request.get_json(silent=True) or {}
        if "voter_token" in data and isinstance(data["voter_token"], str):
            return data["voter_token"].strip()
    token_param = request.args.get("voter_token")
    if token_param:
        return token_param.strip()
    return ""


@community_bp.route("/api/complaints/check-clarity", methods=["POST"])
def check_clarity():
    """
    POST /api/complaints/check-clarity
    Analyse complaint text for clarity and completeness before submission.
    """
    if not request.is_json:
        return jsonify({
            "error": "Invalid Content-Type. Request body must be JSON."
        }), 400

    data = request.get_json(silent=True) or {}
    complaint_text = data.get("complaint_text", "")
    if not isinstance(complaint_text, str):
        return jsonify({"error": "Field 'complaint_text' must be a string."}), 400

    try:
        result = check_complaint_clarity(complaint_text)
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Error checking clarity: {e}", exc_info=True)
        return jsonify({"error": "Failed to analyze complaint clarity."}), 500


@community_bp.route("/api/complaints/check-duplicates", methods=["POST"])
def check_duplicates():
    """
    POST /api/complaints/check-duplicates
    Compare new complaint text against existing database complaints using TF-IDF and cosine similarity.
    """
    if not request.is_json:
        return jsonify({
            "error": "Invalid Content-Type. Request body must be JSON."
        }), 400

    data = request.get_json(silent=True) or {}
    complaint_text = data.get("complaint_text", "")
    if not isinstance(complaint_text, str):
        return jsonify({"error": "Field 'complaint_text' must be a string."}), 400

    threshold = float(data.get("threshold", 0.35))
    exclude_id = data.get("exclude_complaint_id")

    try:
        result = find_similar_complaints(
            complaint_text=complaint_text,
            threshold=threshold,
            exclude_complaint_id=exclude_id
        )
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Error checking duplicates: {e}", exc_info=True)
        return jsonify({"error": "Failed to check for similar complaints."}), 500


@community_bp.route("/api/community/complaints", methods=["GET"])
def list_community_complaints():
    """
    GET /api/community/complaints
    Returns complaints with live vote counts, ranked via Smart Priority Ranking:
    - High priority group sorted by descending votes
    - Medium priority group sorted by descending votes
    - Low priority group sorted by descending votes
    """
    voter_token = get_request_voter_token()
    category = request.args.get("category")
    status = request.args.get("status")

    try:
        complaints = get_community_complaints(
            voter_token=voter_token,
            category_filter=category,
            status_filter=status
        )
        return jsonify({
            "success": True,
            "count": len(complaints),
            "complaints": complaints
        }), 200
    except Exception as e:
        logger.error(f"Error retrieving community complaints: {e}", exc_info=True)
        return jsonify({"error": "Failed to load community complaints."}), 500


@community_bp.route("/api/community/complaints/<complaint_id>/vote", methods=["POST"])
def vote(complaint_id):
    """
    POST /api/community/complaints/<complaint_id>/vote
    Record an upvote using an anonymous voter token.
    """
    voter_token = get_request_voter_token()
    if not voter_token:
        return jsonify({
            "error": "Voter token is required. Send via 'X-Voter-Token' header or 'voter_token' body parameter."
        }), 400

    try:
        result = record_vote(complaint_id, voter_token)
        if not result.get("success") and result.get("already_voted"):
            return jsonify(result), 409
        return jsonify(result), 200
    except KeyError as e:
        return jsonify({"error": str(e).strip("'")}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error recording vote on {complaint_id}: {e}", exc_info=True)
        return jsonify({"error": "Failed to record vote."}), 500


@community_bp.route("/api/community/complaints/<complaint_id>/vote", methods=["DELETE"])
def unvote(complaint_id):
    """
    DELETE /api/community/complaints/<complaint_id>/vote
    Remove an existing upvote for the current browser voter token.
    """
    voter_token = get_request_voter_token()
    if not voter_token:
        return jsonify({
            "error": "Voter token is required. Send via 'X-Voter-Token' header or 'voter_token' parameter."
        }), 400

    try:
        result = remove_vote(complaint_id, voter_token)
        return jsonify(result), 200
    except KeyError as e:
        return jsonify({"error": str(e).strip("'")}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error removing vote on {complaint_id}: {e}", exc_info=True)
        return jsonify({"error": "Failed to remove vote."}), 500
