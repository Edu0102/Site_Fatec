"""Ponto de entrada do FRCont.exe: roda o portal no servidor do escritório e oferece os comandos de admin.

FRCont.exe                          -> serve o portal (waitress, porta PORTA ou 80)
FRCont.exe criar-admin              -> cria o primeiro admin (pede nome, e-mail e senha)
FRCont.exe redefinir-senha EMAIL    -> define uma nova senha para uma conta
FRCont.exe tutorial                 -> cria o POP do tutorial (uma vez)
FRCont.exe backup [PASTA]           -> copia o banco e os arquivos de POP para uma pasta com data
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
    """Roda o portal até o processo ser parado. Grava logs no arquivo rotativo, inclusive os erros de inicialização."""
    logs = paths.locations()["logs"]
    os.makedirs(logs, exist_ok=True)
    handler = RotatingFileHandler(os.path.join(logs, "frcont.log"), maxBytes=1_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()  # os logs do waitress passam por aqui, então um handler cobre os dois
    root.addHandler(handler)  # antes do create_app: os erros dele também precisam chegar ao log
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
    """Copia o banco (API de backup do SQLite) e os arquivos de POP para dest_root/AAAA-MM-DD_HHMM[-n]. Retorna essa pasta."""
    db_path = app.config["DATABASE"]
    if not os.path.isfile(db_path):  # verificado primeiro: conectar criaria um arquivo vazio e um backup inútil
        raise FileNotFoundError(errno.ENOENT, "Banco de dados não encontrado", db_path)
    os.makedirs(dest_root, exist_ok=True)
    base = os.path.join(dest_root, datetime.now().strftime("%Y-%m-%d_%H%M"))
    dest, n = base, 2
    while True:  # outro backup no mesmo minuto recebe um sufixo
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
    """Pede a senha duas vezes; duas respostas vazias dão `default`, quando existe. Retorna a senha, ou None
    (mensagem já impressa) quando ela é curta demais ou as duas respostas são diferentes."""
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
    """True para nenhum argumento (servir) ou para um comando conhecido com o número certo de argumentos."""
    if not argv:
        return True
    command, rest = argv[0], argv[1:]
    return ((command in ("criar-admin", "tutorial") and not rest)
            or (command == "redefinir-senha" and len(rest) == 1)
            or (command == "backup" and len(rest) <= 1))


def main(argv, app=None, ask=input, ask_secret=getpass.getpass):
    """Roda um comando; retorna o código de saída."""
    if not valid_command(argv):  # antes do create_app, para que um erro de digitação nunca toque no banco
        print(USAGE)
        return 2
    if not argv:
        return serve(app)
    if app is None:
        try:
            app = create_app()
        except RuntimeError as e:  # o create_app lança esse erro quando SECRET_KEY está ausente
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
