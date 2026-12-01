import os

import pytest
from pathlib import Path

import paths
import servidor
from repositories import users
from security import verify_password
from app import create_app
from servidor import main, make_backup
from tests.conftest import register, login


@pytest.fixture
def server_log(tmp_path, monkeypatch):
    """Aponta o log do servidor para uma pasta temporária; retorna o caminho do arquivo de log."""
    monkeypatch.setattr(paths, "locations", lambda: {"logs": str(tmp_path / "logs")})
    monkeypatch.delenv("PORTA", raising=False)
    return tmp_path / "logs" / "frcont.log"


def _no_create_app(*args):
    raise AssertionError("create_app não devia ser chamado")


def test_criar_admin_defaults(app):
    assert main(["criar-admin"], app=app, ask=lambda p: "", ask_secret=lambda p: "") == 0
    with app.app_context():
        u = users.get_by_email("admin@test.com")
    assert u["user_role"] == "admin" and u["user_name"] == "Administrador"
    assert verify_password("Senha123", u["user_password_hash"])


def test_criar_admin_twice_fails_cleanly(app, capsys):
    main(["criar-admin"], app=app, ask=lambda p: "", ask_secret=lambda p: "")
    assert main(["criar-admin"], app=app, ask=lambda p: "", ask_secret=lambda p: "") == 1
    assert "já está cadastrado" in capsys.readouterr().out


def test_criar_admin_password_mismatch(app, capsys):
    answers = iter(["senhaboa123", "outrasenha9"])
    assert main(["criar-admin"], app=app, ask=lambda p: "", ask_secret=lambda p: next(answers)) == 1
    assert "não conferem" in capsys.readouterr().out
    with app.app_context():
        assert users.get_by_email("admin@test.com") is None


def test_criar_admin_short_password(app, capsys):
    assert main(["criar-admin"], app=app, ask=lambda p: "", ask_secret=lambda p: "curta") == 1
    assert "pelo menos 8 caracteres" in capsys.readouterr().out
    with app.app_context():
        assert users.get_by_email("admin@test.com") is None


def test_redefinir_senha(app, client):
    register(client)
    answers = iter(["novasenha99", "novasenha99"])
    assert main(["redefinir-senha", "ana@test.com"], app=app, ask_secret=lambda p: next(answers)) == 0
    assert login(client, password="novasenha99").status_code == 200


def test_redefinir_senha_mismatch_and_unknown(app, client, capsys):
    register(client)
    answers = iter(["novasenha99", "outra12345"])
    assert main(["redefinir-senha", "ana@test.com"], app=app, ask_secret=lambda p: next(answers)) == 1
    assert "não conferem" in capsys.readouterr().out
    assert main(["redefinir-senha", "x@test.com"], app=app, ask_secret=lambda p: "novasenha99") == 1
    assert "E-mail não encontrado." in capsys.readouterr().out


def test_redefinir_senha_short_password(app, client, capsys):
    register(client)
    assert main(["redefinir-senha", "ana@test.com"], app=app, ask_secret=lambda p: "curta") == 1
    assert "pelo menos 8 caracteres" in capsys.readouterr().out


def test_tutorial_command_twice_is_ok(app, capsys):
    main(["criar-admin"], app=app, ask=lambda p: "", ask_secret=lambda p: "")
    assert main(["tutorial"], app=app) == 0
    assert "POP tutorial criado." in capsys.readouterr().out
    assert main(["tutorial"], app=app) == 0
    assert "já existe" in capsys.readouterr().out


def test_backup_copies_db_and_pops(app, tmp_path):
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    (Path(app.config["UPLOAD_FOLDER"]) / "pop-1-abc.pdf").write_bytes(b"%PDF")
    first = make_backup(app, str(tmp_path / "backups"))
    second = make_backup(app, str(tmp_path / "backups"))      # mesmo minuto -> pasta diferente
    assert first != second
    assert (Path(first) / "database.db").stat().st_size > 0
    assert (Path(first) / "Pop" / "pop-1-abc.pdf").read_bytes() == b"%PDF"


def test_backup_without_uploads_folder(app, tmp_path):
    assert (Path(make_backup(app, str(tmp_path / "b"))) / "Pop").is_dir()


def test_unknown_command(app, capsys):
    assert main(["xyz"], app=app) == 2
    assert "Uso" in capsys.readouterr().out


def test_bad_arguments_show_usage_without_opening_database(monkeypatch, capsys):
    monkeypatch.setattr(servidor, "create_app", _no_create_app)
    assert main(["xyz"]) == 2
    assert main(["criar-admin", "extra"]) == 2
    assert "Uso" in capsys.readouterr().out


def test_command_without_secret_key_says_so(monkeypatch, capsys):
    def no_key():
        raise RuntimeError("SECRET_KEY environment variable is required.")
    monkeypatch.setattr(servidor, "create_app", no_key)
    assert main(["tutorial"]) == 1
    out = capsys.readouterr().out
    assert "SECRET_KEY" in out and "Traceback" not in out


def test_serve_start_up_error_goes_to_log(server_log, monkeypatch):
    def no_key():
        raise RuntimeError("SECRET_KEY environment variable is required.")
    monkeypatch.setattr(servidor, "create_app", no_key)
    assert main([]) == 1
    log = server_log.read_text(encoding="utf-8")
    assert "SECRET_KEY environment variable is required." in log
    assert "Portal parado" in log


def test_serve_bad_port_is_logged(server_log, monkeypatch):
    monkeypatch.setenv("PORTA", "oito")
    monkeypatch.setattr(servidor.waitress, "serve", lambda *a, **k: pytest.fail("waitress não devia subir"))
    assert main([], app=object()) == 1
    assert "ValueError" in server_log.read_text(encoding="utf-8")


def test_backup_missing_database_creates_no_folder(app, tmp_path):
    os.remove(app.config["DATABASE"])
    dest = tmp_path / "b"
    with pytest.raises(FileNotFoundError):
        make_backup(app, str(dest))
    assert not dest.exists() or not any(dest.iterdir())


def test_backup_command_missing_database(app, tmp_path, capsys):
    os.remove(app.config["DATABASE"])
    assert main(["backup", str(tmp_path / "b")], app=app) == 1
    assert "Banco de dados não encontrado" in capsys.readouterr().out


def test_backup_folder_with_space(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE": str(tmp_path / "com espaço" / "test.db")})
    first = make_backup(app, str(tmp_path / "meus backups"))
    assert (Path(first) / "database.db").stat().st_size > 0
    assert (Path(first) / "Pop").is_dir()
