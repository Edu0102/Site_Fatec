import sqlite3

import demo_data


def test_demo_database_is_built_once(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test")
    monkeypatch.setenv("FRCONT_DB", "unused")  # restaurado após o teste; main() define o caminho abaixo
    path = tmp_path / "demo.db"
    assert demo_data.main(["demo_data.py", str(path)]) == 0
    con = sqlite3.connect(path)
    assert con.execute('SELECT COUNT(*) FROM "User"').fetchone()[0] == 4
    assert con.execute('SELECT COUNT(*) FROM "User" WHERE user_role = \'admin\'').fetchone()[0] == 1
    assert con.execute('SELECT COUNT(*) FROM "Department"').fetchone()[0] == 3
    con.close()
    assert demo_data.main(["demo_data.py", str(path)]) == 1  # recusa um arquivo existente
