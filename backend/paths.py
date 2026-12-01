"""Onde o app encontra seus dados, arquivos estáticos, schema e .env: a árvore de código-fonte ou o exe empacotado."""
import os
import sys


def locations():
    """Caminhos absolutos para esta execução. FRCONT_DB, se definido, substitui o banco (e os uploads ficam ao lado dele)."""
    if getattr(sys, "frozen", False):
        system = os.path.dirname(sys.executable)  # ...\FRCONT WORKFLOW\system
        root = os.path.dirname(system)
        bundle = sys._MEIPASS  # pasta de descompactação do PyInstaller
        loc = {
            "database": os.path.join(root, "database", "database.db"),
            "uploads": os.path.join(root, "Pop"),
            "static": os.path.join(bundle, "wwwroot"),
            "schema": os.path.join(bundle, "schema.sql"),
            "env": os.path.join(system, ".env"),
            "logs": os.path.join(system, "logs"),
            "backups": os.path.join(root, "backups"),
        }
    else:
        backend = os.path.dirname(os.path.abspath(__file__))
        loc = {
            "database": os.path.join(backend, "database.db"),
            "uploads": os.path.join(backend, "uploads"),
            "static": os.path.join(backend, "..", "wwwroot"),
            "schema": os.path.join(backend, "schema.sql"),
            "env": os.path.join(backend, ".env"),
            "logs": os.path.join(backend, "logs"),
            "backups": os.path.join(backend, "backups"),
        }
    override = os.environ.get("FRCONT_DB")
    if override:
        loc["database"] = override
        loc["uploads"] = os.path.join(os.path.dirname(override), "uploads")
    return {key: os.path.abspath(value) for key, value in loc.items()}
