from setup_data import TUTORIAL_CHECKS, reset_password
from tests.conftest import login, register


def test_reset_password_changes_login(app, client):
    register(client)
    login(client)
    assert reset_password(app, "ANA@test.com", "novasenha99") is True
    assert client.get("/api/auth/me").status_code == 401          # sessão antiga descartada
    assert login(client, password="mypassword123").status_code == 401
    assert login(client, password="novasenha99").status_code == 200


def test_reset_password_unknown_email(app):
    assert reset_password(app, "nobody@test.com", "novasenha99") is False


def test_tutorial_text_has_no_apostrophe():
    assert all("POP's" not in t for t in TUTORIAL_CHECKS)
