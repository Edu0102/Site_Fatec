import os
import secrets

from flask import Blueprint, current_app, jsonify, request, send_from_directory, session

from auth import current_user, login_required, role_required
from repositories import pops
from routes import POP_UNAVAILABLE, json_field

bp = Blueprint("pops", __name__)
STATUSES = ("draft", "published", "archived")
CATEGORIES = ("POP", "Protocolo", "Manual", "Formulário", "Outro documento")
NOT_FOUND = {"error": "POP not found."}
MAX_FILE_BYTES = 20 * 1024 * 1024
TOO_BIG = {"error": "File is too large."}
FILE_TYPES = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".txt", ".png", ".jpg", ".jpeg"}


def _pop_fields(default_status):
    """Campos do POP validados a partir do corpo JSON, ou uma tupla de resposta de erro."""
    title = json_field("title").strip()
    if not title:
        return None, (jsonify(error="Title is required."), 400)
    status = json_field("status").strip().lower() or default_status
    if status not in STATUSES:
        return None, (jsonify(error="Status must be draft, published or archived."), 400)
    category = json_field("category").strip() or "POP"
    if category not in CATEGORIES:
        return None, (jsonify(error="Category must be POP, Protocolo, Manual, Formulário or Outro documento."), 400)
    description, version = (json_field(k).strip() or None for k in ("description", "version"))
    return (title, description, version, category, status), None


@bp.get("/pops")
@login_required
def list_pops():
    """POPs que o usuário pode ver (admins: todos)."""
    return jsonify(pops.list_visible(session["user_id"], current_user()["user_role"]))


@bp.get("/pops/<int:pop_id>")
@login_required
def get_pop(pop_id):
    """Um POP, se o usuário puder vê-lo."""
    pop = pops.get_visible_dict(pop_id, session["user_id"], current_user()["user_role"])
    return (jsonify(pop), 200) if pop else (jsonify(POP_UNAVAILABLE), 404)


@bp.post("/pops")
@role_required("admin")
def create_pop():
    """Admins criam um POP; o status padrão é draft."""
    fields, error = _pop_fields("draft")
    if error:
        return error
    return jsonify(message="POP created.", id=pops.add(session["user_id"], *fields))


@bp.put("/pops/<int:pop_id>")
@role_required("admin")
def update_pop(pop_id):
    """Admins substituem os campos de um POP; status é obrigatório."""
    fields, error = _pop_fields(None)
    if error:
        return error
    if not pops.update(session["user_id"], pop_id, *fields):
        return jsonify(NOT_FOUND), 404
    return jsonify(message="POP updated.")


@bp.post("/pops/<int:pop_id>/archive")
@role_required("admin")
def archive_pop(pop_id):
    """Admins arquivam um POP (POPs nunca são excluídos)."""
    if not pops.archive(session["user_id"], pop_id):
        return jsonify(NOT_FOUND), 404
    return jsonify(message="POP archived.")


@bp.put("/pops/<int:pop_id>/file")
@role_required("admin")
def upload_pop_file(pop_id):
    """Admins anexam (ou substituem) o documento do POP (campo multipart "file", máximo de 20 MB)."""
    file = request.files.get("file")
    name = os.path.basename((file.filename or "").replace("\\", "/")) if file else ""  # nunca confie em caminhos enviados pelo cliente
    if not name:
        return jsonify(error="File is required."), 400
    ext = os.path.splitext(name)[1].lower()
    if ext not in FILE_TYPES:
        return jsonify(error="File type not allowed (use PDF, Office, text or image files)."), 400
    if pops.get_visible(pop_id, session["user_id"], "admin") is None:
        return jsonify(NOT_FOUND), 404
    data = file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        return jsonify(TOO_BIG), 413
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    stored = f"pop-{pop_id}-{secrets.token_hex(8)}{ext}"
    with open(os.path.join(folder, stored), "wb") as f:
        f.write(data)
    try:
        old = pops.set_file(session["user_id"], pop_id, stored, name, len(data))
    except Exception:
        os.remove(os.path.join(folder, stored))  # não deixe um arquivo que nenhum POP aponta
        raise
    if old and os.path.basename(old) == old and os.path.exists(os.path.join(folder, old)):
        os.remove(os.path.join(folder, old))
    return jsonify(message="File saved.")


@bp.get("/pops/<int:pop_id>/file")
@login_required
def download_pop_file(pop_id):
    """O documento do POP, para quem pode ver o POP."""
    pop = pops.get_visible(pop_id, session["user_id"], current_user()["user_role"])
    if pop is None:
        return jsonify(POP_UNAVAILABLE), 404
    if not pop["pop_file_name"]:
        return jsonify(error="This POP has no file."), 404
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], pop["pop_file_path"], as_attachment=True,
                               download_name=pop["pop_file_name"])
