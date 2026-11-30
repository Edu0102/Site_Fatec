import os
import sys

from app import create_app
import paths


def test_source_locations(monkeypatch):
    monkeypatch.delenv("FRCONT_DB", raising=False)
    loc = paths.locations()
    assert loc["database"].endswith(os.path.join("backend", "database.db"))
    assert loc["static"].endswith("wwwroot") and os.path.isdir(loc["static"])


def test_frozen_locations(monkeypatch, tmp_path):
    monkeypatch.delenv("FRCONT_DB", raising=False)
    exe = tmp_path / "FRCONT WORKFLOW" / "system" / "FRCont.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
    loc = paths.locations()
    root = tmp_path / "FRCONT WORKFLOW"
    assert loc["database"] == str(root / "database" / "database.db")
    assert loc["uploads"] == str(root / "Pop")
    assert loc["backups"] == str(root / "backups")
    assert loc["env"] == str(root / "system" / ".env")
    assert loc["logs"] == str(root / "system" / "logs")
    assert loc["schema"] == str(tmp_path / "bundle" / "schema.sql")
    assert loc["static"] == str(tmp_path / "bundle" / "wwwroot")


def test_db_override_env(monkeypatch, tmp_path):
    monkeypatch.setenv("FRCONT_DB", str(tmp_path / "demo.db"))
    loc = paths.locations()
    assert loc["database"] == str(tmp_path / "demo.db")
    assert loc["uploads"] == str(tmp_path / "uploads")


def test_app_creates_missing_data_folders(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "x", "DATABASE": str(tmp_path / "database" / "database.db"),
                      "UPLOAD_FOLDER": str(tmp_path / "Pop")})
    assert (tmp_path / "database" / "database.db").exists() and (tmp_path / "Pop").is_dir()


def test_app_defaults_come_from_locations(monkeypatch, tmp_path):
    monkeypatch.delenv("FRCONT_DB", raising=False)
    monkeypatch.setenv("SECRET_KEY", "x")
    monkeypatch.setattr(paths, "locations", lambda: {
        "database": str(tmp_path / "d" / "database.db"), "uploads": str(tmp_path / "u"),
        "static": os.path.join(os.path.dirname(paths.__file__), "..", "wwwroot"),
        "schema": os.path.join(os.path.dirname(paths.__file__), "schema.sql"),
        "env": str(tmp_path / "none.env"), "logs": str(tmp_path / "logs"), "backups": str(tmp_path / "b")})
    app = create_app({"TESTING": True})
    assert app.config["DATABASE"] == str(tmp_path / "d" / "database.db")
    assert app.config["UPLOAD_FOLDER"] == str(tmp_path / "u")
    assert app.config["BACKUP_FOLDER"] == str(tmp_path / "b")
    assert app.config["SCHEMA"] == os.path.join(os.path.dirname(paths.__file__), "schema.sql")
    assert (tmp_path / "u").is_dir()
