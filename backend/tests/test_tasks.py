from tests.conftest import login, login_basic, register


def test_unauthenticated(client):
    for method, path in [("get", "/api/me/tasks"), ("post", "/api/me/tasks"), ("put", "/api/me/tasks/1"),
                         ("delete", "/api/me/tasks/1"), ("post", "/api/me/tasks/reset")]:
        assert client.open(path, method=method, json={}).status_code == 401


def test_add_tick_reset_delete(client):
    login_basic(client)
    assert client.post("/api/me/tasks", json={"text": "  Conferir   e-mails "}).json == {"message": "Task created.", "id": 1}
    client.post("/api/me/tasks", json={"text": "Ligar para o cliente"})
    rows = client.get("/api/me/tasks").json
    assert [(r["id"], r["text"], r["isDone"]) for r in rows] == [(1, "Conferir e-mails", False), (2, "Ligar para o cliente", False)]
    assert client.put("/api/me/tasks/1", json={"isDone": True}).json == {"message": "Task updated."}
    assert client.get("/api/me/tasks").json[0]["isDone"] is True
    assert client.post("/api/me/tasks/reset").json == {"message": "Tasks unticked."}
    assert all(not r["isDone"] for r in client.get("/api/me/tasks").json)
    assert client.delete("/api/me/tasks/2").json == {"message": "Task deleted."}
    assert [r["id"] for r in client.get("/api/me/tasks").json] == [1]


def test_validation(client):
    login_basic(client)
    for body in ({}, {"text": "   "}, {"text": "x" * 121}, {"text": 5}):
        r = client.post("/api/me/tasks", json=body)
        assert r.status_code == 400 and r.json == {"error": "Task text is required (max 120 characters)."}
    client.post("/api/me/tasks", json={"text": "A"})
    r = client.put("/api/me/tasks/1", json={"isDone": "yes"})
    assert r.status_code == 400 and r.json == {"error": "isDone must be true or false."}


def test_tasks_are_private(client):
    login_basic(client)
    client.post("/api/me/tasks", json={"text": "Minha"})
    register(client, email="bia@test.com", name="Bia")
    login(client, "bia@test.com")
    assert client.get("/api/me/tasks").json == []
    assert client.put("/api/me/tasks/1", json={"isDone": True}).status_code == 404
    r = client.delete("/api/me/tasks/1")
    assert r.status_code == 404 and r.json == {"error": "Task not found."}
    client.post("/api/me/tasks/reset")
    login(client, "ana@test.com")
    assert len(client.get("/api/me/tasks").json) == 1
