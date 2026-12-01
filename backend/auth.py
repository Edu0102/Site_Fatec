from functools import wraps

from flask import g, jsonify, session

from repositories import users

NOT_AUTHENTICATED = {"error": "Not authenticated."}
FORBIDDEN = {"error": "Forbidden."}


def current_user():
    """O registro do usuário logado no banco (em cache por requisição); None se a sessão não for válida."""
    if "current_user" not in g:
        user = users.get_by_id(session["user_id"]) if "user_id" in session else None
        valid = user is not None and user["is_active"] == 1 and session.get("sv") == user["user_session_version"]
        g.current_user = user if valid else None
    return g.current_user


def login_required(view):
    """Responde 401 em JSON, a menos que a sessão pertença a um usuário ativo com a versão de sessão atual."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            session.clear()
            return jsonify(NOT_AUTHENTICATED), 401
        return view(*args, **kwargs)
    return wrapper


def role_required(role):
    """Responde 401 se não estiver logado, 403 se o papel do usuário no banco não for `role`."""
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(*args, **kwargs):
            if current_user()["user_role"] != role:
                return jsonify(FORBIDDEN), 403
            return view(*args, **kwargs)
        return wrapper
    return decorator
