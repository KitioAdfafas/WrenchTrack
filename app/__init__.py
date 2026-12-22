import os

from flask import Flask, redirect, render_template, url_for
from flask_wtf.csrf import CSRFProtect, generate_csrf
from markupsafe import Markup

from . import auth, db, jobs, limits, photos, shop, status

csrf = CSRFProtect()

def create_app(instance_path=None):
    """Build the app. Tests pass a temporary instance_path, normal use leaves it out."""
    app = Flask(__name__, instance_path=instance_path, instance_relative_config=True)

    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env and set a real value."
        )

    app.config.from_mapping(
        SECRET_KEY=secret_key,
        DATABASE=os.path.join(app.instance_path, "wrenchtrack.sqlite"),
        SHOP_TIMEZONE=os.environ.get("SHOP_TIMEZONE", "Europe/Skopje"),
        CURRENCY=os.environ.get("CURRENCY", "MKD"),
        PHOTO_QUALITY=int(os.environ.get("PHOTO_QUALITY", "75")),
        PHOTO_MAX_SIDE=int(os.environ.get("PHOTO_MAX_SIDE", "2000")),
        MAX_CONTENT_LENGTH=50 * 1024 * 1024,
        SESSION_COOKIE_SAMESITE="Lax",
        WTF_CSRF_TIME_LIMIT=None,
    )

    os.makedirs(app.instance_path, exist_ok=True)

    csrf.init_app(app)
    app.jinja_env.globals["csrf_field"] = lambda: Markup(
        f'<input type="hidden" name="csrf_token" value="{generate_csrf()}">'
    )

    db.init_app(app)
    auth.init_app(app)
    limits.init_app(app)
    photos.init_app(app)
    shop.init_app(app)
    status.init_app(app)
    app.register_blueprint(jobs.bp)

    @app.route("/")
    def home():
        return redirect(url_for("jobs.dashboard"))

    @app.route("/health")
    def health():
        return "WrenchTrack is running"

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("500.html"), 500

    return app