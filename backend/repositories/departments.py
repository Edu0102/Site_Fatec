import sqlite3

from db import get_db
from repositories import users, utc_now


def get_all():
    """Todos os departamentos como {id, name, code, isActive, icon}."""
    rows = get_db().execute(
        'SELECT department_id, department_name, department_code, is_active, department_icon FROM "Department"').fetchall()
    return [{"id": r["department_id"], "name": r["department_name"] or "", "code": r["department_code"] or "",
             "isActive": r["is_active"] == 1, "icon": r["department_icon"]} for r in rows]


def add(actor_user_id, name, code, icon):
    """Insere um departamento se quem executa for um admin ativo: "ok", "conflict" ou "forbidden"."""
    if not users.is_active_admin(actor_user_id):
        return "forbidden"
    db = get_db()
    now = utc_now()
    try:
        db.execute(
            'INSERT INTO "Department" (department_name, department_code, department_icon, is_active, created_at_utc, '
            'updated_at_utc) VALUES (?, ?, ?, 1, ?, ?)', (name, code, icon, now, now))
        db.commit()
        return "ok"
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            return "conflict"
        raise


def update(department_id, name, code, is_active, icon):
    """Renomeia / recodifica / (des)ativa um departamento; icon None mantém o atual. "ok", "not_found" ou "conflict"."""
    db = get_db()
    try:
        cur = db.execute(
            'UPDATE "Department" SET department_name = ?, department_code = ?, is_active = ?, '
            'department_icon = COALESCE(?, department_icon), updated_at_utc = ? WHERE department_id = ?',
            (name, code, 1 if is_active else 0, icon, utc_now(), department_id))
        db.commit()
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            return "conflict"
        raise
    return "ok" if cur.rowcount else "not_found"
