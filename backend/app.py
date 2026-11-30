import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, request

import db
import paths


def create_app(test_config=None):
    """Build the Flask app: config, database and routes."""
    loc = paths.locations()
    load_dotenv(loc["env"])
    app = Flask(__name__, static_folder=loc["static"], static_url_path="")  # the pages and /api share one address, so the login cookie works
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DATABASE=loc["database"],
        UPLOAD_FOLDER=loc["uploads"],
        SCHEMA=loc["schema"],
        BACKUP_FOLDER=loc["backups"],
        SESSION_COOKIE_NAME="site_auth",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",  # ASP.NET cookie default
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SESSION_REFRESH_EACH_REQUEST=True,
        MAX_CONTENT_LENGTH=21 * 1024 * 1024,  # POP files are 20 MB max (photos check their own 2 MB); + multipart overhead
    )
    if test_config:
        app.config.update(test_config)
        if "DATABASE" in test_config and "UPLOAD_FOLDER" not in test_config:
            # uploads live next to a database given on its own (tests get a temp folder this way)
            app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(app.config["DATABASE"]), "uploads")
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY environment variable is required.")
    for folder in {os.path.dirname(app.config["DATABASE"]), app.config["UPLOAD_FOLDER"]}:
        if folder:  # ":memory:" has no folder
            os.makedirs(folder, exist_ok=True)

    app.teardown_appcontext(db.close_db)
    db.init_db(app)

    from routes import (auth, checklists, departments, feedback, links, phones, photos, pop_departments, pop_links,
                        pop_phones, pops, standard_checks, tags, tasks, tools, user_departments, users)
    for module in (auth, users, departments, user_departments, pops, pop_departments, standard_checks, checklists,
                   feedback, photos, links, pop_links, phones, pop_phones, tools, tags, tasks):
        app.register_blueprint(module.bp, url_prefix="/api")

    @app.after_request
    def security_headers(response):
        """No MIME sniffing (uploads and photos), no framing (clickjacking), no full URLs leaking to other sites,
        and API answers are never cached (they hold personal data)."""
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(413)
    def too_large(e):
        """JSON instead of Flask's HTML page when a request body is too big."""
        return jsonify(pops.TOO_BIG), 413

    @app.get("/")
    def root():
        """The portal's home page."""
        return app.send_static_file("index.html")

    return app


if __name__ == "__main__":
    # The debugger runs Python from the browser: only on when asked for (FLASK_DEBUG=1 in .env)
    create_app().run(debug=os.environ.get("FLASK_DEBUG") == "1")
