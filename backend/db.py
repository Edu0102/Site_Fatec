import os
import sqlite3

from flask import current_app, g


def get_db():
    """Retorna a conexão SQLite desta requisição, abrindo-a no primeiro uso."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Fecha a conexão da requisição, se ela tiver sido aberta."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Cria as tabelas a partir do schema.sql (CREATE TABLE IF NOT EXISTS)."""
    with open(app.config["SCHEMA"], encoding="utf-8") as f:
        schema = f.read()
    with app.app_context():
        db = get_db()
        old_phone_table = _set_aside_old_phone_table(db)
        db.executescript(schema)
        if old_phone_table or _columns(db, "PhoneNumber_old"):  # segundo caso: uma inicialização que parou no meio da migração
            _copy_old_phones(db)
        _add_missing_columns(db)


def _columns(db, table):
    """Nomes das colunas de uma tabela; conjunto vazio se a tabela não existir."""
    return {r[1] for r in db.execute(f'PRAGMA table_info("{table}")')}


def _set_aside_old_phone_table(db):
    """Renomeia o PhoneNumber da versão anterior aos contatos (phone_number UNIQUE, sem nome) para que o schema.sql possa criar o novo."""
    cols = _columns(db, "PhoneNumber")
    if not cols or "contact_name" in cols:
        return False
    db.commit()
    db.execute("PRAGMA foreign_keys = OFF")  # PopPhone continua apontando para "PhoneNumber", preenchida abaixo
    db.execute("PRAGMA legacy_alter_table = ON")  # não reescreve a referência do PopPhone ao nome antigo
    db.execute('ALTER TABLE "PhoneNumber" RENAME TO "PhoneNumber_old"')
    db.execute("PRAGMA legacy_alter_table = OFF")
    return True


def _copy_old_phones(db):
    """Move as linhas antigas de telefone para a nova tabela, com os mesmos ids; o número também serve de nome (antes não havia nome)."""
    db.execute('INSERT INTO "PhoneNumber" (phone_id, contact_name, phone_number, created_at_utc, updated_at_utc) '
               'SELECT phone_id, phone_number, phone_number, created_at_utc, updated_at_utc FROM "PhoneNumber_old"')
    db.execute('DROP TABLE "PhoneNumber_old"')
    db.commit()
    db.execute("PRAGMA foreign_keys = ON")


def _add_missing_columns(db):
    """Adiciona colunas que o CREATE TABLE IF NOT EXISTS não consegue acrescentar a um arquivo de banco mais antigo."""
    if "user_session_version" not in _columns(db, "User"):
        db.execute('ALTER TABLE "User" ADD COLUMN user_session_version INTEGER NOT NULL DEFAULT 0')
        db.commit()
    if "link_title" not in _columns(db, "Link"):
        for col in ("link_title", "link_description", "link_subject"):
            db.execute(f'ALTER TABLE "Link" ADD COLUMN {col} TEXT NOT NULL DEFAULT \'\'')
        db.execute('UPDATE "Link" SET link_title = link_path')  # links antigos não tinham título
        db.commit()
    # uma verificação por coluna, para que uma inicialização interrompida possa terminar na próxima vez
    for table, col, ddl in (("Pop", "pop_file_name", "TEXT"), ("Pop", "pop_file_size", "INTEGER"),
                            ("Pop", "pop_category", "TEXT NOT NULL DEFAULT 'POP'"),
                            ("Department", "department_icon", "TEXT NOT NULL DEFAULT 'bi-folder'")):
        if col not in _columns(db, table):
            db.execute(f'ALTER TABLE "{table}" ADD COLUMN {col} {ddl}')
            db.commit()
