import logging
from flask import Flask, jsonify
from flask_cors import CORS
from database.db import init_db
from routes.complaint_routes import complaint_bp
from routes.predict_routes import predict_bp
from routes.community_routes import community_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("fixup_backend")


def create_app(db_path: str = None) -> Flask:
    """
    Application factory for the FixUp Flask backend.
    """
    app = Flask(__name__)

    # Enable CORS for React frontend integration
    CORS(app, resources={r"/api/*": {"origins": "*"}}, expose_headers=["X-Voter-Token"], allow_headers=["Content-Type", "X-Voter-Token"])

    # Initialize SQLite database
    init_db(db_path)

    # Register modular blueprints
    app.register_blueprint(complaint_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(community_bp)

    # Global HTTP error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "Bad request."}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": "Method not allowed for this endpoint."}), 405

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "Internal server error."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "0.0.0.0")
    logger.info(f"Starting FixUp Flask Backend on http://{host}:{port} ...")
    app.run(host=host, port=port, debug=False)
