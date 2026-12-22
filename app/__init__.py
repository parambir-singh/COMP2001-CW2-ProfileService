"""Flask application factory."""
from flask import Flask, jsonify, redirect, request
from .config import Config
from .extensions import limiter

def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    if len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("JWT_SECRET must contain at least 32 characters.")
    limiter.init_app(app)

    from .api import blueprint
    app.register_blueprint(blueprint)

    @app.get("/")
    def home():
        return redirect("/api/v1/docs")

    @app.get("/health")
    @limiter.exempt
    def health():
        return {"status": "ok"}

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(message="Request body is too large."), 413

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
