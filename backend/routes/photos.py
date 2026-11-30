from flask import Blueprint, Response, jsonify, request, session

from auth import login_required, role_required
from repositories import photos

bp = Blueprint("photos", __name__)
MAX_PHOTO_BYTES = 2 * 1024 * 1024
TOO_BIG = {"error": "Photo must be at most 2 MB."}
NOT_FOUND = {"error": "Photo not found."}


def image_type(data):
    """O tipo MIME da imagem a partir dos primeiros bytes do arquivo; None se não for JPEG, PNG ou WebP."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@bp.put("/me/photo")
@login_required
def save_my_photo():
    """Envia ou substitui a foto do usuário logado (campo multipart "photo")."""
    file = request.files.get("photo")
    data = file.read(MAX_PHOTO_BYTES + 1) if file else b""
    if not data:
        return jsonify(error="Photo is required."), 400
    if len(data) > MAX_PHOTO_BYTES:
        return jsonify(TOO_BIG), 413
    content_type = image_type(data)
    if content_type is None:
        return jsonify(error="Photo must be a JPEG, PNG or WebP image."), 400
    photos.save(session["user_id"], data, content_type)
    return jsonify(message="Photo saved.")


@bp.get("/users/<int:user_id>/photo")
@login_required
def get_photo(user_id):
    """Qualquer usuário logado pode ver a foto de um usuário."""
    row = photos.get(user_id)
    if row is None:
        return jsonify(NOT_FOUND), 404
    return Response(row["photo_data"], mimetype=row["photo_content_type"], headers={"X-Content-Type-Options": "nosniff"})


@bp.delete("/me/photo")
@login_required
def delete_my_photo():
    """Remove a própria foto do usuário logado."""
    return (jsonify(message="Photo deleted."), 200) if photos.delete(session["user_id"]) else (jsonify(NOT_FOUND), 404)


@bp.delete("/users/<int:user_id>/photo")
@role_required("admin")
def delete_user_photo(user_id):
    """Admins podem remover a foto de qualquer um (por exemplo, uma imprópria)."""
    return (jsonify(message="Photo deleted."), 200) if photos.delete(user_id) else (jsonify(NOT_FOUND), 404)
