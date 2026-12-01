from flask import Blueprint, jsonify, session

from auth import login_required
from repositories import tasks
from routes import json_bool, json_field

bp = Blueprint("tasks", __name__)
NOT_FOUND = {"error": "Task not found."}


@bp.get("/me/tasks")
@login_required
def list_tasks():
    """As tarefas pessoais do usuário logado."""
    return jsonify(tasks.list_for_user(session["user_id"]))


@bp.post("/me/tasks")
@login_required
def create_task():
    """Adiciona uma tarefa pessoal (espaços reduzidos, no máximo 120 caracteres)."""
    text = " ".join(json_field("text").split())
    if not text or len(text) > 120:
        return jsonify(error="Task text is required (max 120 characters)."), 400
    return jsonify(message="Task created.", id=tasks.add(session["user_id"], text))


@bp.put("/me/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    """Marca ou desmarca uma tarefa do usuário."""
    is_done = json_bool("isDone")
    if is_done is None:
        return jsonify(error="isDone must be true or false."), 400
    if not tasks.set_done(session["user_id"], task_id, is_done):
        return jsonify(NOT_FOUND), 404
    return jsonify(message="Task updated.")


@bp.delete("/me/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    """Exclui uma tarefa do usuário."""
    if not tasks.delete(session["user_id"], task_id):
        return jsonify(NOT_FOUND), 404
    return jsonify(message="Task deleted.")


@bp.post("/me/tasks/reset")
@login_required
def reset_tasks():
    """Desmarca todas as tarefas do usuário ("Desmarcar todas")."""
    tasks.reset(session["user_id"])
    return jsonify(message="Tasks unticked.")
