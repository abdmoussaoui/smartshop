import os
import secrets
from pathlib import Path
from flask import Flask, abort, request, session
from .db import init_app as init_db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    key_path = Path(app.instance_path) / "secret.key"
    if test_config and test_config.get("SECRET_KEY"):
        secret = test_config["SECRET_KEY"]
    else:
        secret = os.environ.get("SMARTSHOP_SECRET_KEY")
        if not secret:
            if not key_path.exists():
                try:
                    with key_path.open("x", encoding="utf-8") as key_file:
                        key_file.write(secrets.token_hex(32))
                except FileExistsError:
                    pass
            secret = key_path.read_text(encoding="utf-8").strip()
    app.config.from_mapping(SECRET_KEY=secret, DATABASE=str(Path(app.instance_path) / "smartshop.sqlite"), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=1024 * 1024)
    if test_config:
        app.config.update(test_config)
    init_db(app)

    @app.before_request
    def csrf_protect():
        if request.method == "POST":
            token = session.get("csrf_token")
            if not token or not secrets.compare_digest(token, request.form.get("csrf_token", "")):
                abort(400)

    @app.context_processor
    def globals_for_templates():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"], "cart_count": sum(session.get("cart", {}).values())}

    @app.template_filter("money")
    def money(cents):
        return f"{cents / 100:,.2f}".replace(",", " ").replace(".", ",") + " DH"

    from .routes import bp
    app.register_blueprint(bp)
    return app
