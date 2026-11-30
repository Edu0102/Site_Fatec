import re

from flask import Blueprint, jsonify, session

from auth import login_required, role_required
from repositories import departments
from routes import json_bool, json_field, to_http

bp = Blueprint("departments", __name__)
CONFLICT = "This department code already exists."


def _code_and_icon():
    """Código opcional (em maiúsculas, None quando vazio, para que vários departamentos possam ficar sem código) e ícone
    (nome de um Bootstrap Icons, None quando ausente ou inválido)."""
    code = json_field("code").strip().upper() or None
    icon = json_field("icon").strip()
    return code, (icon if re.fullmatch(r"bi-[a-z0-9-]+", icon) else None)


@bp.get("/departments")
@login_required
def list_departments():
    """Todos os departamentos, para qualquer usuário logado."""
    return jsonify(departments.get_all())


@bp.post("/departments")
@login_required
def create_department():
    """Cria um departamento; a verificação de admin é feita no banco de dados."""
    name = json_field("name").strip()
    if not name:
        return jsonify(error="Name is required."), 400
    code, icon = _code_and_icon()
    result = departments.add(session["user_id"], name, code, icon or "bi-folder")
    return to_http(result, "Department created.", "Department not found.", CONFLICT)


@bp.put("/departments/<int:department_id>")
@role_required("admin")
def update_department(department_id):
    """Admins renomeiam, recodificam, trocam o ícone ou (des)ativam um departamento; departamentos inativos deixam de dar acesso aos POPs."""
    name, is_active = json_field("name").strip(), json_bool("isActive")
    code, icon = _code_and_icon()
    if not name:
        return jsonify(error="Name is required."), 400
    if is_active is None:
        return jsonify(error="isActive must be true or false."), 400
    return to_http(departments.update(department_id, name, code, is_active, icon), "Department updated.",
                   "Department not found.", CONFLICT)
