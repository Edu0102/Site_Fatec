from db import get_db
from repositories import pops
from seed import seed_test_data
from setup_data import create_admin
from tests.conftest import login


def test_seed_logins_and_visibility(app, client):
    seed_test_data(app)
    seed_test_data(app)  # rodar duas vezes não pode duplicar nada
    with app.app_context():
        db = get_db()
        assert db.execute('SELECT COUNT(*) FROM "User"').fetchone()[0] == 3
        assert db.execute('SELECT COUNT(*) FROM "Pop"').fetchone()[0] == 2  # POP de teste + POP do tutorial
        basic_id = db.execute('SELECT user_id FROM "User" WHERE user_email = ?', ("basic@test.com",)).fetchone()[0]
        assert pops.get_visible(1, basic_id, "basic") is not None
    assert login(client, "admin@test.com").status_code == 200
    assert client.get("/api/auth/me").json["role"] == "admin"
    assert login(client, "basic@test.com").status_code == 200
    assert login(client, "inactive@test.com").status_code == 401


def test_create_admin(app, client):
    assert create_admin(app, "boss@site.com", "Boss", "a-long-password") is True
    assert create_admin(app, "boss@site.com", "Boss", "a-long-password") is False  # já existe
    assert login(client, "boss@site.com", "a-long-password").status_code == 200
    assert client.get("/api/auth/me").json["role"] == "admin"


def test_tutorial_pop(app, client):
    from setup_data import seed_tutorial
    from tests.conftest import run_sql
    run_sql(app, 'INSERT INTO "Department" (department_name, is_active) VALUES (?, 1)', ("Fiscal",))
    run_sql(app, 'INSERT INTO "Department" (department_name, is_active) VALUES (?, 0)', ("Antigo",))
    assert seed_tutorial(app) is False  # ainda não há admin para ser o autor
    create_admin(app, "boss@site.com", "Boss", "a-long-password")
    assert seed_tutorial(app) is True
    assert seed_tutorial(app) is False  # já está lá
    with app.app_context():
        db = get_db()
        pop = db.execute('SELECT pop_id, pop_status FROM "Pop" WHERE pop_title = ?', ("Como usar o portal",)).fetchall()
        assert len(pop) == 1 and pop[0][1] == "published"
        assert db.execute('SELECT COUNT(*) FROM "StandardCheck" WHERE pop_id = ?', (pop[0][0],)).fetchone()[0] == 6
        assert db.execute('SELECT COUNT(*) FROM "PopDepartment" WHERE pop_id = ?', (pop[0][0],)).fetchone()[0] == 1
