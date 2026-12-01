import sqlite3

from db import get_db
from repositories import utc_now


def assign(user_id, department_id, access_type, valid_from=None, expires_at=None):
    """Adiciona um usuário a um departamento a partir de valid_from (padrão: agora) até expires_at (padrão: nunca):
    "ok", "not_found" (usuário/departamento inexistente) ou "conflict" (já tem um vínculo atual ou agendado)."""
    db = get_db()
    now = utc_now()
    try:
        cur = db.execute(
            'INSERT INTO "UserDepartment" (user_id, department_id, access_type, valid_from_utc, expires_at_utc) '
            'SELECT ?, ?, ?, ?, ? '
            'WHERE NOT EXISTS (SELECT 1 FROM "UserDepartment" WHERE user_id = ? AND department_id = ? '
            'AND revoked_at_utc IS NULL AND (expires_at_utc IS NULL OR expires_at_utc > ?))',
            (user_id, department_id, access_type, valid_from or now, expires_at, user_id, department_id, now))
        db.commit()
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY:
            return "not_found"
        raise
    return "ok" if cur.rowcount else "conflict"


def list_for_user(user_id):
    """Os departamentos atuais do usuário (não revogados, já iniciados e não expirados), por nome."""
    now = utc_now()
    rows = get_db().execute(
        'SELECT DISTINCT d.department_id, d.department_name, d.department_code, d.is_active, d.department_icon FROM "UserDepartment" ud '
        'JOIN "Department" d ON d.department_id = ud.department_id WHERE ud.user_id = ? AND ud.revoked_at_utc IS NULL '
        'AND (ud.valid_from_utc IS NULL OR ud.valid_from_utc <= ?) AND (ud.expires_at_utc IS NULL OR ud.expires_at_utc > ?) '
        'ORDER BY d.department_name', (user_id, now, now)).fetchall()
    return [{"id": r[0], "name": r[1] or "", "code": r[2] or "", "isActive": r[3] == 1, "icon": r[4]} for r in rows]


def colleagues(user_id):
    """Os departamentos ativos atuais do usuário, cada um com seus membros ativos atuais (sem e-mails)."""
    now = utc_now()
    result = []
    for dept in list_for_user(user_id):
        if not dept["isActive"]:
            continue
        rows = get_db().execute(
            'SELECT u.user_id, u.user_name, MIN(ud.expires_at_utc IS NOT NULL) FROM "UserDepartment" ud '
            'JOIN "User" u ON u.user_id = ud.user_id WHERE ud.department_id = ? AND u.is_active = 1 '
            'AND ud.revoked_at_utc IS NULL AND (ud.valid_from_utc IS NULL OR ud.valid_from_utc <= ?) '
            'AND (ud.expires_at_utc IS NULL OR ud.expires_at_utc > ?) GROUP BY u.user_id ORDER BY u.user_name, u.user_id',
            (dept["id"], now, now)).fetchall()
        result.append({"id": dept["id"], "name": dept["name"],
                       "members": [{"id": r[0], "name": r[1] or "", "temporary": r[2] == 1} for r in rows]})
    return result


def members(department_id):
    """Membros atuais de um departamento, por nome."""
    now = utc_now()
    rows = get_db().execute(
        'SELECT u.user_id, u.user_name, u.user_email, ud.access_type FROM "UserDepartment" ud '
        'JOIN "User" u ON u.user_id = ud.user_id WHERE ud.department_id = ? AND ud.revoked_at_utc IS NULL '
        'AND (ud.valid_from_utc IS NULL OR ud.valid_from_utc <= ?) AND (ud.expires_at_utc IS NULL OR ud.expires_at_utc > ?) '
        'ORDER BY u.user_name, u.user_id', (department_id, now, now)).fetchall()
    return [{"id": r[0], "name": r[1] or "", "email": r[2] or "", "accessType": r[3]} for r in rows]


def remove(user_id, department_id):
    """Revoga o vínculo ativo do usuário (mantido como histórico); False se ele não era membro."""
    db = get_db()
    now = utc_now()
    cur = db.execute(
        'UPDATE "UserDepartment" SET revoked_at_utc = ? WHERE user_id = ? AND department_id = ? '
        'AND revoked_at_utc IS NULL AND (expires_at_utc IS NULL OR expires_at_utc > ?)',
        (now, user_id, department_id, now))
    db.commit()
    return cur.rowcount > 0
