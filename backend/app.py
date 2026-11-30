import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, request

import db
import paths


def create_app(test_config=None):
    """Monta o app Flask: configuração, banco de dados e rotas."""
    loc = paths.locations()
    load_dotenv(loc["env"])
    app = Flask(__name__, static_folder=loc["static"], static_url_path="")  # as páginas e a /api usam o mesmo endereço, então o cookie de login funciona
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DATABASE=loc["database"],
        UPLOAD_FOLDER=loc["uploads"],
        SCHEMA=loc["schema"],
        BACKUP_FOLDER=loc["backups"],
        SESSION_COOKIE_NAME="site_auth",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",  # padrão do cookie do ASP.NET
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        SESSION_REFRESH_EACH_REQUEST=True,
        MAX_CONTENT_LENGTH=21 * 1024 * 1024,  # arquivos POP têm no máximo 20 MB (fotos verificam os próprios 2 MB); + overhead do multipart
    )
    if test_config:
        app.config.update(test_config)
        if "DATABASE" in test_config and "UPLOAD_FOLDER" not in test_config:
            # uploads ficam ao lado de um banco informado à parte (os testes usam uma pasta temporária assim)
            app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(app.config["DATABASE"]), "uploads")
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY environment variable is required.")
    for folder in {os.path.dirname(app.config["DATABASE"]), app.config["UPLOAD_FOLDER"]}:
        if folder:  # ":memory:" não tem pasta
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
        """Sem MIME sniffing (uploads e fotos), sem frames (clickjacking), sem URLs completas vazando para outros sites,
        e as respostas da API nunca são guardadas em cache (elas contêm dados pessoais)."""
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(413)
    def too_large(e):
        """JSON em vez da página HTML do Flask quando o corpo da requisição é grande demais."""
        return jsonify(pops.TOO_BIG), 413

    @app.get("/")
    def root():
        """A página inicial do portal."""
        return app.send_static_file("index.html")

    return app


if __name__ == "__main__":
    # o depurador roda Python pelo navegador: só fica ligado quando pedido (FLASK_DEBUG=1 no .env)
    create_app().run(debug=os.environ.get("FLASK_DEBUG") == "1")
