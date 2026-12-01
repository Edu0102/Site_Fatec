"""Verificações de segurança contra um cliente que manipula requisições: papéis, sessões, atribuição em massa, injeção de SQL,
tipos confusos e os cabeçalhos de resposta. A camada SQL usa apenas placeholders ?; estes testes garantem isso."""
import sqlite3

from itsdangerous import URLSafeTimedSerializer

from tests.conftest import login, login_admin, login_basic, register, run_sql, set_user


def role_of(app, user_id):
    con = sqlite3.connect(app.config["DATABASE"])
    role = con.execute('SELECT user_role FROM "User" WHERE user_id = ?', (user_id,)).fetchone()[0]
    con.close()
    return role


def test_only_an_admin_can_promote_or_demote(app, client):
    login_basic(client)                                   # usuário 1, básico
    register(client, email="bia@test.com", name="Bia")    # usuário 2, básico
    for target in (1, 2):                                 # nem ele mesmo, nem outra pessoa
        r = client.put(f"/api/users/{target}", json={"role": "admin"})
        assert r.status_code == 403 and r.json == {"error": "Forbidden."}
    assert role_of(app, 1) == role_of(app, 2) == "basic"


def test_admin_promotes_and_demotes_others_but_never_themselves(app, client):
    login_admin(app, client)                              # usuário 1, admin
    register(client, email="bia@test.com", name="Bia")    # usuário 2
    assert client.put("/api/users/2", json={"role": "admin"}).json == {"message": "User updated."}
    assert role_of(app, 2) == "admin"
    assert client.put("/api/users/2", json={"role": "basic"}).status_code == 200
    assert role_of(app, 2) == "basic"
    r = client.put("/api/users/1", json={"role": "basic"})
    assert r.status_code == 409 and role_of(app, 1) == "admin"  # sempre sobra um admin


def test_role_values_are_checked(app, client):
    login_admin(app, client)
    register(client, email="bia@test.com", name="Bia")
    for role in ("superadmin", "ADMIN ' OR 1=1 --", ["admin"], {"r": "admin"}, True, 1, ""):
        r = client.put("/api/users/2", json={"role": role})
        assert r.status_code == 400, role
    assert role_of(app, 2) == "basic"


def test_demoted_admin_loses_admin_routes_at_once(app, client):
    login_admin(app, client)
    other = app.test_client()
    register(other, email="bia@test.com", name="Bia")
    set_user(app, "bia@test.com", user_role="admin")
    login(other, "bia@test.com")
    assert other.get("/api/admin/users").status_code == 200
    client.put("/api/users/2", json={"role": "basic"})
    assert other.get("/api/admin/users").status_code == 403  # não precisa de novo login: o papel é lido do banco


def test_deactivated_admin_is_locked_out(app, client):
    login_admin(app, client)
    set_user(app, "ana@test.com", is_active=0)
    assert client.get("/api/admin/users").status_code == 401


def test_creating_a_user_ignores_role_and_status_fields(app, client):
    login_admin(app, client)
    body = {"name": "Eva", "email": "eva@test.com", "password": "mypassword123", "role": "admin", "isActive": False,
            "user_role": "admin", "user_id": 99}
    new_id = client.post("/api/users", json=body).json["id"]
    assert new_id != 99 and role_of(app, new_id) == "basic"


def test_tampered_or_forged_session_cookie_is_rejected(app, client):
    login_basic(client)
    cookie = client.get_cookie("site_auth")
    client.set_cookie("site_auth", cookie.value[:-2] + ("AA" if not cookie.value.endswith("AA") else "BB"))
    assert client.get("/api/auth/me").status_code == 401
    # um cookie assinado com uma chave chutada, dizendo ser o usuário 1, também é ignorado
    forged = URLSafeTimedSerializer("not-the-key", salt="cookie-session", signer_kwargs={"key_derivation": "hmac", "digest_method": __import__("hashlib").sha1})
    client.set_cookie("site_auth", forged.dumps({"user_id": 1, "sv": 0}))
    assert client.get("/api/auth/me").status_code == 401


def test_sql_injection_payloads_are_plain_text(app, client):
    assert login(client, "' OR '1'='1' --", "x' OR 'x'='x").status_code == 401
    assert login(client, 'admin@test.com" OR 1=1; --', "mypassword123").status_code == 401
    login_admin(app, client)
    evil = "x'); DROP TABLE \"User\"; --"
    assert client.post("/api/links", json={"title": evil, "url": "https://a.com", "tags": [evil[:40]]}).status_code == 200
    assert client.post("/api/me/tasks", json={"text": evil}).status_code == 200
    assert client.post("/api/departments", json={"name": evil, "code": "1' OR '1'='1"}).status_code == 200
    assert client.get("/api/links").json[0]["title"] == evil      # guardado como texto
    assert client.get("/api/me/tasks").json[0]["text"] == evil
    assert client.get("/api/auth/me").status_code == 200           # a tabela User continua lá
    run_sql(app, 'SELECT 1 FROM "User"')


def test_ids_in_the_url_must_be_numbers(app, client):
    login_admin(app, client)
    for path in ("/api/users/1%20OR%201=1", "/api/pops/1;DROP", "/api/links/abc", "/api/me/tasks/-1x"):
        assert client.put(path, json={}).status_code in (404, 405), path


def test_json_routes_ignore_form_posts(app, client):
    # um formulário HTML cross-site só consegue enviar corpos form-encoded ou text/plain; as rotas JSON os leem como vazios
    login_admin(app, client)
    r = client.post("/api/users", data={"name": "X", "email": "x@test.com", "password": "mypassword123"})
    assert r.status_code == 400
    r = client.post("/api/users", data='{"name": "X", "email": "x@test.com", "password": "mypassword123"}',
                    content_type="text/plain")
    assert r.status_code == 400


def test_security_headers(client):
    for path in ("/login.html", "/api/auth/me"):
        h = client.get(path).headers
        assert h["X-Content-Type-Options"] == "nosniff"
        assert h["X-Frame-Options"] == "DENY"
        assert h["Referrer-Policy"] == "same-origin"
    assert client.get("/api/auth/me").headers["Cache-Control"] == "no-store"
