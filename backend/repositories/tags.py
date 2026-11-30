"""Filtros (tags) da Central de Links ("link") e da Lista telefônica ("phone"); cada página tem sua própria lista."""
import sqlite3

from db import get_db

# escopo -> (tabela de ligação, coluna do id do item); nomes de tabela nunca vêm da entrada do usuário
JOINS = {"link": ("LinkTag", "link_id"), "phone": ("PhoneTag", "phone_id")}


def get_all(scope):
    """Os filtros do escopo como {id, name}, por nome."""
    rows = get_db().execute('SELECT tag_id, tag_name FROM "Tag" WHERE tag_scope = ? ORDER BY tag_name',
                            (scope,)).fetchall()
    return [{"id": r["tag_id"], "name": r["tag_name"]} for r in rows]


def add(scope, name):
    """Cria um filtro; retorna seu id, ou "conflict" se o escopo já o tiver (sem diferenciar maiúsculas)."""
    db = get_db()
    try:
        cur = db.execute('INSERT INTO "Tag" (tag_scope, tag_name) VALUES (?, ?)', (scope, name))
        db.commit()
    except sqlite3.IntegrityError as e:
        if e.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            return "conflict"
        raise
    return cur.lastrowid


def delete(tag_id):
    """Exclui um filtro e o remove de todos os itens; False se ele não existia."""
    db = get_db()
    for table, _ in JOINS.values():
        db.execute(f'DELETE FROM "{table}" WHERE tag_id = ?', (tag_id,))
    cur = db.execute('DELETE FROM "Tag" WHERE tag_id = ?', (tag_id,))
    db.commit()
    return cur.rowcount > 0


def names_for(scope, item_ids):
    """{id do item: [nomes das tags, ordenados]} para os itens informados; itens sem tags não aparecem."""
    table, col = JOINS[scope]
    ids = list(item_ids)
    rows = get_db().execute(
        f'SELECT j.{col} AS item_id, t.tag_name FROM "{table}" j JOIN "Tag" t ON t.tag_id = j.tag_id '
        f'WHERE j.{col} IN (SELECT value FROM json_each(?)) ORDER BY t.tag_name', (str(ids),)).fetchall()
    result = {}
    for r in rows:
        result.setdefault(r["item_id"], []).append(r["tag_name"])
    return result


def set_for(scope, item_id, names):
    """Substitui as tags de um item, criando os filtros que faltarem (o mesmo nome em outra capitalização reaproveita o existente). Quem chama faz o commit."""
    # shortcut: NOCASE dobra só ASCII ("Débitos" e "DÉBITOS" são duas tags); dobrar em Python se isso aparecer.
    db = get_db()
    clear_for(scope, item_id)
    table, col = JOINS[scope]
    for name in names:
        db.execute('INSERT OR IGNORE INTO "Tag" (tag_scope, tag_name) VALUES (?, ?)', (scope, name))
        db.execute(f'INSERT OR IGNORE INTO "{table}" ({col}, tag_id) '
                   'SELECT ?, tag_id FROM "Tag" WHERE tag_scope = ? AND tag_name = ?', (item_id, scope, name))


def clear_for(scope, item_id):
    """Remove todas as tags de um item. Quem chama faz o commit."""
    table, col = JOINS[scope]
    get_db().execute(f'DELETE FROM "{table}" WHERE {col} = ?', (item_id,))
