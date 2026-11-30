import io
import os

from tests.conftest import give_access, login, login_admin, login_basic, make_pop, register, run_sql, set_user

PDF = b"%PDF-1.4 test"


def upload(client, pop_id, data=PDF, name="manual.pdf"):
    return client.put(f"/api/pops/{pop_id}/file", data={"file": (io.BytesIO(data), name)}, content_type="multipart/form-data")


def stored_files(app):
    folder = app.config["UPLOAD_FOLDER"]
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def test_upload_and_download(app, client):
    login_admin(app, client)
    pop = make_pop(app)
    assert upload(client, pop).get_json() == {"message": "File saved."}
    got = client.get(f"/api/pops/{pop}")
    assert (got.json["fileName"], got.json["fileSize"]) == ("manual.pdf", len(PDF))
    assert "filePath" not in got.json  # o nome guardado nunca sai do servidor
    r = client.get(f"/api/pops/{pop}/file")
    assert r.status_code == 200 and r.data == PDF
    assert 'filename=manual.pdf' in r.headers["Content-Disposition"]


def test_replacing_removes_the_old_file(app, client):
    login_admin(app, client)
    pop = make_pop(app)
    upload(client, pop)
    upload(client, pop, b"second", "notes.txt")
    assert len(stored_files(app)) == 1
    assert client.get(f"/api/pops/{pop}/file").data == b"second"


def test_upload_rules(app, client):
    login_admin(app, client)
    pop = make_pop(app)
    r = upload(client, pop, b"MZ", "virus.exe")
    assert r.status_code == 400 and r.json == {"error": "File type not allowed (use PDF, Office, text or image files)."}
    r = client.put(f"/api/pops/{pop}/file", data={}, content_type="multipart/form-data")
    assert r.status_code == 400 and r.json == {"error": "File is required."}
    assert upload(client, 999).status_code == 404
    r = upload(client, pop, b"x" * (20 * 1024 * 1024 + 1), "big.pdf")
    assert r.status_code == 413 and r.json == {"error": "File is too large."}
    assert stored_files(app) == []


def test_upload_name_cannot_escape_the_folder(app, client):
    login_admin(app, client)
    pop = make_pop(app)
    assert upload(client, pop, PDF, "../../evil.pdf").status_code == 200
    assert client.get(f"/api/pops/{pop}").json["fileName"] == "evil.pdf"
    assert all(f.startswith(f"pop-{pop}-") for f in stored_files(app))


def test_only_admin_uploads_and_only_viewers_download(app, client):
    register(client, email="admin@test.com")
    set_user(app, "admin@test.com", user_role="admin")
    login_basic(client, email="basic@test.com", name="Basic")
    pop = make_pop(app)
    assert upload(client, pop).status_code == 403
    login(client, "admin@test.com")
    upload(client, pop)
    login(client, "basic@test.com")
    assert client.get(f"/api/pops/{pop}/file").status_code == 404  # ainda não compartilhado com o usuário
    give_access(app, 2, pop)
    assert client.get(f"/api/pops/{pop}/file").status_code == 200


def test_download_without_file(app, client):
    login_admin(app, client)
    pop = make_pop(app)
    r = client.get(f"/api/pops/{pop}/file")
    assert r.status_code == 404 and r.json == {"error": "This POP has no file."}


def test_category_and_departments(app, client):
    login_admin(app, client)
    run_sql(app, 'INSERT INTO "Department" (department_name, is_active) VALUES (?, 1)', ("Fiscal",))
    new = client.post("/api/pops", json={"title": "A", "status": "published"}).json["id"]
    assert client.get(f"/api/pops/{new}").json["category"] == "POP"
    r = client.post("/api/pops", json={"title": "B", "category": "Receita"})
    assert r.status_code == 400 and r.json == {"error": "Category must be POP, Protocolo, Manual, Formulário or Outro documento."}
    assert client.put(f"/api/pops/{new}", json={"title": "A", "status": "published", "category": "Manual"}).status_code == 200
    client.post("/api/pop-departments", json={"popId": new, "departmentId": 1})
    pop = client.get("/api/pops").json[0]
    assert (pop["category"], pop["departmentIds"]) == ("Manual", [1])


def test_file_path_is_not_writable(app, client):
    login_admin(app, client)
    new = client.post("/api/pops", json={"title": "A", "filePath": "../../app.py"}).json["id"]
    assert client.get(f"/api/pops/{new}/file").status_code == 404
