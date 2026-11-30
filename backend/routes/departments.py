import re

from flask import Blueprint, jsonify, session

from auth import login_required, role_required
from repositories import departments
from routes import json_bool, json_field, to_http

bp = Blueprint("departments", __name__)
CONFLICT = "This department code already exists."


def _code_and_icon():
    """Optional code (upper-cased, None when blank, so several departments can go without one) and icon
    (a Bootstrap Icons name, None when missing or invalid)."""
    code = json_field("code").strip().upper() or None
    icon = json_field("icon").strip()
    return code, (icon if re.fullmatch(r"bi-[a-z0-9-]+", icon) else None)


@bp.get("/departments")
@login_required
def list_departments():
    """All departments, for any logged-in user."""
    return jsonify(departments.get_all())


@bp.post("/departments")
@login_required
def create_department():
    """Create a department; the admin check is done against the database."""
    name = json_field("name").strip()
    if not name:
        return jsonify(error="Name is required."), 400
    code, icon = _code_and_icon()
    result = departments.add(session["user_id"], name, code, icon or "bi-folder")
    return to_http(result, "Department created.", "Department not found.", CONFLICT)


@bp.put("/departments/<int:department_id>")
@role_required("admin")
def update_department(department_id):
    """Admins rename, recode, re-icon or (de)activate a department; inactive departments stop granting POP access."""
    name, is_active = json_field("name").strip(), json_bool("isActive")
    code, icon = _code_and_icon()
    if not name:
        return jsonify(error="Name is required."), 400
    if is_active is None:
        return jsonify(error="isActive must be true or false."), 400
    return to_http(departments.update(department_id, name, code, is_active, icon), "Department updated.",
                   "Department not found.", CONFLICT)
