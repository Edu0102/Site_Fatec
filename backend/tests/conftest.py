import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    # App novo, com seu próprio banco temporário, para cada teste
    return create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE": str(tmp_path / "test.db")})


@pytest.fixture
def client(app):
    # cliente HTTP de teste que mantém os cookies entre as requisições
    return app.test_client()


def register(client, email="ana@test.com", password="mypassword123", name="Ana"):
    # Cria um usuário básico ativo direto no banco (o cadastro por HTTP é só para admin)
    from repositories import users
    from security import hash_password
    with client.application.app_context():
        users.add(name, email.strip().lower(), hash_password(password))


def sign_up(client, email="ana@test.com", password="mypassword123", name="Ana"):
    # POST /api/users (o cliente precisa estar logado como admin)
    return client.post("/api/users", json={"name": name, "email": email, "password": password})


def login(client, email="ana@test.com", password="mypassword123"):
    # POST /login com as credenciais informadas
    return client.post("/api/auth/login", json={"email": email, "password": password})


def login_basic(client, email="ana@test.com", name="Ana"):
    # Cadastra um usuário básico e faz login; retorna o cliente
    register(client, email=email, name=name)
    login(client, email=email)
    return client


def login_admin(app, client, email="ana@test.com", name="Ana"):
    # Cadastra um usuário, promove-o a admin no banco e depois faz login; retorna o cliente
    register(client, email=email, name=name)
    set_user(app, email, user_role="admin")
    login(client, email=email)
    return client


def set_user(app, email, **cols):
    # Altera colunas de um usuário diretamente no banco (papel, flag de ativo, hash)
    import sqlite3
    allowed = {"user_role", "is_active", "user_password_hash"}
    con = sqlite3.connect(app.config["DATABASE"])
    for col, value in cols.items():
        assert col in allowed
        con.execute(f'UPDATE "User" SET {col} = ? WHERE user_email = ?', (value, email))
    con.commit()
    con.close()


def run_sql(app, sql, params=()):
    # Executa um comando de escrita no banco de testes; retorna o id da nova linha
    import sqlite3
    con = sqlite3.connect(app.config["DATABASE"])
    cur = con.execute(sql, params)
    con.commit()
    con.close()
    return cur.lastrowid


def make_pop(app, creator_id=1, status="published", title="POP 1"):
    # Insere um POP diretamente; retorna seu pop_id
    return run_sql(app, 'INSERT INTO "Pop" (created_by, updated_by, pop_title, pop_status) VALUES (?, ?, ?, ?)',
                   (creator_id, creator_id, title, status))


def give_access(app, user_id, pop_id, valid_from=None, expires=None, revoked=None):
    # Coloca o usuário em um novo departamento que pode ver o POP
    dept = run_sql(app, 'INSERT INTO "Department" (department_name, department_code, is_active) VALUES (?, ?, 1)',
                   (f"D{pop_id}-{user_id}", f"D{pop_id}U{user_id}"))
    run_sql(app, 'INSERT INTO "PopDepartment" (pop_id, department_id) VALUES (?, ?)', (pop_id, dept))
    run_sql(app, 'INSERT INTO "UserDepartment" (user_id, department_id, access_type, valid_from_utc, expires_at_utc, revoked_at_utc) '
                 'VALUES (?, ?, ?, ?, ?, ?)', (user_id, dept, "member", valid_from, expires, revoked))
