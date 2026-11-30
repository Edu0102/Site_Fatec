import time

from flask import Blueprint, current_app, jsonify, request, session

from auth import NOT_AUTHENTICATED, current_user, login_required
from repositories import users
from routes import json_field
from security import hash_password, verify_password

bp = Blueprint("auth", __name__)
MAX_FAILS, LOCK_SECONDS = 5, 15 * 60
TOO_MANY = {"error": "Too many attempts. Try again in 15 minutes."}
# verificado quando o e-mail não existe, para que um e-mail errado leve o mesmo tempo que uma senha errada
DUMMY_HASH = hash_password("not-a-real-password")


def _fails():
    """Logins falhos por (IP, e-mail): {chave: (contagem, horário da primeira falha)}.
    shortcut: guardado na memória deste processo (perdido ao reiniciar, não compartilhado); serve para um único processo do servidor."""
    return current_app.extensions.setdefault("login_fails", {})


@bp.post("/auth/login")
def login():
    """Inicia uma sessão; toda falha responde o mesmo 401. 5 falhas bloqueiam aquele e-mail naquele IP por 15 minutos."""
    email, now = json_field("email").strip().lower(), time.time()
    fails, key = _fails(), (request.remote_addr, email)
    count, since = fails.get(key, (0, now))
    if now - since >= LOCK_SECONDS:
        count, since = 0, now
    if count >= MAX_FAILS:
        return jsonify(TOO_MANY), 429
    user = users.get_by_email(email)
    password_ok = verify_password(json_field("password"), user["user_password_hash"] if user else DUMMY_HASH)
    if user is None or user["is_active"] != 1 or not password_ok:
        if len(fails) > 10_000:  # remove entradas expiradas para que o dict não cresça para sempre
            for k in [k for k, (_, s) in fails.items() if now - s >= LOCK_SECONDS]:
                del fails[k]
        fails[key] = (count + 1, since)
        return jsonify(NOT_AUTHENTICATED), 401
    fails.pop(key, None)
    session.clear()
    session.permanent = True
    session.update(user_id=user["user_id"], sv=user["user_session_version"])
    return jsonify(message="Logged in.")


@bp.post("/auth/logout")
def logout():
    """Encerra a sessão e invalida cópias do cookie (funciona mesmo sem estar logado)."""
    if current_user() is not None:
        users.bump_session_version(session["user_id"])
    session.clear()
    return jsonify(message="Logged out.")


@bp.get("/auth/me")
@login_required
def me():
    """Quem está logado, a partir do cookie de sessão."""
    user = current_user()
    return jsonify(id=user["user_id"], name=user["user_name"] or "", email=user["user_email"] or "",
                   role=user["user_role"] or "user")
