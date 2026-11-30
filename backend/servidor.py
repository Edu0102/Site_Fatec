"""Entry point of FRCont.exe: runs the portal on the office server and offers the admin commands.

FRCont.exe                          -> serve the portal (waitress, port PORTA or 80)
FRCont.exe criar-admin              -> create the first admin (asks name, e-mail and password)
FRCont.exe redefinir-senha EMAIL    -> set a new password for an account
FRCont.exe tutorial                 -> create the tutorial POP (once)
FRCont.exe backup [PASTA]           -> copy database and POP files to a dated folder
"""
import errno
import getpass
import logging
import os
import shutil
import sqlite3
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

import waitress

import paths
from app import create_app
from setup_data import create_admin, reset_password, seed_tutorial

MIN_PASSWORD = 8
USAGE = ("Uso: FRCont.exe [criar-admin | redefinir-senha EMAIL | tutorial | backup [PASTA]]\n"
         "Sem comando, o portal fica no ar.")


def serve(app=None):
    """Run the portal until the process is stopped. Logs to the rotating file, start-up errors included."""
    logs = paths.locations()["logs"]
    os.makedirs(logs, exist_ok=True)
    handler = RotatingFileHandler(os.path.join(logs, "frcont.log"), maxBytes=1_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()  # waitress logs propagate here, so one handler covers both
    root.addHandler(handler)  # before create_app: its errors must reach the log too
    root.setLevel(logging.INFO)
    try:
        port = int(os.environ.get("PORTA") or "80")
        if app is None:
            app = create_app()
        logging.info("Portal iniciado na porta %d", port)
        waitress.serve(app, host="0.0.0.0", port=port)
        return 0
    except Exception:
        logging.exception("Falha ao iniciar ou manter o portal no ar")
        return 1
    finally:
        logging.info("Portal parado")
        root.removeHandler(handler)
        handler.close()


def make_backup(app, dest_root):
    """Copy the database (SQLite backup API) and the POP files into dest_root/AAAA-MM-DD_HHMM[-n]. Returns that folder."""
    db_path = app.config["DATABASE"]
    if not os.path.isfile(db_path):  # checked first: connecting would create an empty file and a useless backup
        raise FileNotFoundError(errno.ENOENT, "Banco de dados não encontrado", db_path)
    os.makedirs(dest_root, exist_ok=True)
    base = os.path.join(dest_root, datetime.now().strftime("%Y-%m-%d_%H%M"))
    dest, n = base, 2
    while True:  # another backup in the same minute gets a suffix
        try:
            os.mkdir(dest)
            break
        except FileExistsError:
            dest, n = f"{base}-{n}", n + 1

    src = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)
    dst = sqlite3.connect(os.path.join(dest, "database.db"))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()

    uploads = app.config["UPLOAD_FOLDER"]
    if os.path.isdir(uploads):
        shutil.copytree(uploads, os.path.join(dest, "Pop"))
    else:
        os.mkdir(os.path.join(dest, "Pop"))
    return dest


def ask_new_password(ask_secret, default=None):
    """Ask the password twice; two empty answers give `default` when there is one. Returns the password, or None
    (message already printed) when it is too short or the two answers differ."""
    password = ask_secret(f"Senha [{default}]: " if default else "Nova senha: ")
    if password != ask_secret("Repita a senha: "):
        print("As senhas não conferem.")
        return None
    if not password and default:
        return default
    if len(password) < MIN_PASSWORD:
        print(f"A senha precisa de pelo menos {MIN_PASSWORD} caracteres.")
        return None
    return password


def valid_command(argv):
    """True for no arguments (serve) or a known command with the right number of arguments."""
    if not argv:
        return True
    command, rest = argv[0], argv[1:]
    return ((command in ("criar-admin", "tutorial") and not rest)
            or (command == "redefinir-senha" and len(rest) == 1)
            or (command == "backup" and len(rest) <= 1))


def main(argv, app=None, ask=input, ask_secret=getpass.getpass):
    """Run one command; returns the exit code."""
    if not valid_command(argv):  # before create_app, so a typo never touches the database
        print(USAGE)
        return 2
    if not argv:
        return serve(app)
    if app is None:
        try:
            app = create_app()
        except RuntimeError as e:  # create_app raises it when SECRET_KEY is missing
            print(f"Não foi possível abrir o sistema ({e}). Confira o SECRET_KEY no arquivo system\\.env.")
            return 1
    command, rest = argv[0], argv[1:]

    if command == "criar-admin" and not rest:
        email = ask("E-mail [admin@test.com]: ").strip().lower() or "admin@test.com"
        name = ask("Nome [Administrador]: ").strip() or "Administrador"
        password = ask_new_password(ask_secret, default="Senha123")
        if password is None:
            return 1
        if not create_admin(app, email, name, password):
            print("Este e-mail já está cadastrado.")
            return 1
        print("Administrador criado.")
        return 0

    if command == "redefinir-senha" and len(rest) == 1:
        password = ask_new_password(ask_secret)
        if password is None:
            return 1
        if not reset_password(app, rest[0], password):
            print("E-mail não encontrado.")
            return 1
        print("Senha redefinida.")
        return 0

    if command == "tutorial" and not rest:
        print("POP tutorial criado." if seed_tutorial(app) else "POP tutorial já existe (ou ainda não há admin).")
        return 0

    if command == "backup" and len(rest) <= 1:
        folder = rest[0] if rest else app.config["BACKUP_FOLDER"]
        try:
            print(make_backup(app, folder))
        except FileNotFoundError as e:
            print(f"Banco de dados não encontrado: {e.filename}")
            return 1
        return 0

    print(USAGE)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
