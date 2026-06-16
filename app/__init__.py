"""Flask application factory."""

from __future__ import annotations

from pathlib import Path

from flask import Flask

from app.registry import load_registry


def create_app(test_config: dict | None = None) -> Flask:
    root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(root / "app" / "templates"),
        static_folder=str(root / "public"),
        static_url_path="/static",
    )
    app.config["REGISTRY"] = load_registry()

    if test_config:
        app.config.update(test_config)

    from app.routes.dashboard import bp as dashboard_bp
    from app.routes.search import bp as search_bp
    from app.routes.tasks import bp as tasks_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(tasks_bp)

    @app.context_processor
    def inject_globals():
        return {"all_markers": ["TODO", "FIXME", "BUG", "HACK", "NOTE", "REVIEW", "WARNING"]}

    return app
