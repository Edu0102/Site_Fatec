import sqlite3

from db import get_db
from repositories.links import to_dicts


def list_for_pop(pop_id):
    """Links vinculados a um POP, por título."""
    rows = get_db().execute(
        'SELECT l.* FROM "Link" l JOIN "PopLink" pl ON pl.link_id = l.link_id WHERE pl.pop_id = ? ORDER BY l.link_title COLLATE NOCASE, l.link_id',
        (pop_id,)).fetchall()
    return to_dicts(rows)


def assign(pop_id, link_id):
    """Vincula um link a um POP: "ok", "not_found" (POP ou link inexistente) ou "conflict" (já vinculado)."""
    db = get_db()
    try:
        db.execute('INSERT INTO "PopLink" (pop_id, link_id) VALUES (?, ?)', (pop_id, link_id))
        db.commit()
        return "ok"
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY:
            return "not_found"
        if e.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            return "conflict"
        raise


def remove(pop_id, link_id):
    """Desvincula um link de um POP; False se ele não estava vinculado."""
    db = get_db()
    cur = db.execute('DELETE FROM "PopLink" WHERE pop_id = ? AND link_id = ?', (pop_id, link_id))
    db.commit()
    return cur.rowcount > 0
