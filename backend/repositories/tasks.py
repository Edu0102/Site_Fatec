"""Tarefas pessoais da página Checklist; cada chamada se restringe a um usuário."""
from db import get_db
from repositories import utc_now


def list_for_user(user_id):
    """As tarefas do usuário, da mais antiga para a mais recente."""
    rows = get_db().execute('SELECT task_id, task_text, is_done FROM "PersonalTask" WHERE user_id = ? ORDER BY task_id',
                            (user_id,)).fetchall()
    return [{"id": r[0], "text": r[1], "isDone": r[2] == 1} for r in rows]


def add(user_id, text):
    """Insere uma tarefa; retorna seu id."""
    db = get_db()
    cur = db.execute('INSERT INTO "PersonalTask" (user_id, task_text, created_at_utc) VALUES (?, ?, ?)',
                     (user_id, text, utc_now()))
    db.commit()
    return cur.lastrowid


def set_done(user_id, task_id, is_done):
    """Marca ou desmarca uma tarefa do usuário; False se ela não for dele."""
    db = get_db()
    cur = db.execute('UPDATE "PersonalTask" SET is_done = ? WHERE task_id = ? AND user_id = ?',
                     (1 if is_done else 0, task_id, user_id))
    db.commit()
    return cur.rowcount > 0


def delete(user_id, task_id):
    """Exclui uma tarefa do usuário; False se ela não for dele."""
    db = get_db()
    cur = db.execute('DELETE FROM "PersonalTask" WHERE task_id = ? AND user_id = ?', (task_id, user_id))
    db.commit()
    return cur.rowcount > 0


def reset(user_id):
    """Desmarca todas as tarefas do usuário."""
    db = get_db()
    db.execute('UPDATE "PersonalTask" SET is_done = 0 WHERE user_id = ?', (user_id,))
    db.commit()
