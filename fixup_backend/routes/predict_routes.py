import logging
from flask import Blueprint, request, jsonify
from services.ml_service import model_service

logger = logging.getLogger(__name__)

predict_bp = Blueprint("predict", __name__)


@predict_bp.route("/api/health", methods=["GET"])
def health_check():
    """
    GET /api/health
    Health check endpoint verifying backend status and ML model readiness.
    """
    is_ready = model_service.is_loaded()
    status_code = 200 if is_ready else 503
    return jsonify({
        "status": "healthy" if is_ready else "unhealthy",
        "models_loaded": is_ready,
        "service": "FixUp ML Backend"
    }), status_code


@predict_bp.route("/api/predict", methods=["POST"])
def predict():
    """
    POST /api/predict
    Raw ML prediction endpoint for testing and direct inference.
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

    stripped_text = complaint_text.strip()
    if not stripped_text:
        return jsonify({"error": "Field 'complaint_text' cannot be empty or whitespace only."}), 400

    try:
        prediction_result = model_service.predict(stripped_text)
        return jsonify(prediction_result), 200
    except Exception as e:
        logger.error(f"Error during prediction: {e}", exc_info=True)
        return jsonify({
            "error": "An internal error occurred while processing the prediction."
        }), 500
