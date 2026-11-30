from flask import Blueprint, jsonify, session

from auth import login_required
from repositories import tasks
from routes import json_bool, json_field

bp = Blueprint("tasks", __name__)
NOT_FOUND = {"error": "Task not found."}


@bp.get("/me/tasks")
@login_required
def list_tasks():
    """The logged-in user's personal tasks."""
    return jsonify(tasks.list_for_user(session["user_id"]))


@bp.post("/me/tasks")
@login_required
def create_task():
    """Add a personal task (spaces collapsed, 120 characters max)."""
    text = " ".join(json_field("text").split())
    if not text or len(text) > 120:
        return jsonify(error="Task text is required (max 120 characters)."), 400
    return jsonify(message="Task created.", id=tasks.add(session["user_id"], text))


@bp.put("/me/tasks/<int:task_id>")
@login_required
def update_task(task_id):
    """Tick or untick one of the user's tasks."""
    is_done = json_bool("isDone")
    if is_done is None:
        return jsonify(error="isDone must be true or false."), 400
    if not tasks.set_done(session["user_id"], task_id, is_done):
        return jsonify(NOT_FOUND), 404
    return jsonify(message="Task updated.")


@bp.delete("/me/tasks/<int:task_id>")
@login_required
def delete_task(task_id):
    """Delete one of the user's tasks."""
    if not tasks.delete(session["user_id"], task_id):
        return jsonify(NOT_FOUND), 404
    return jsonify(message="Task deleted.")


@bp.post("/me/tasks/reset")
@login_required
def reset_tasks():
    """Untick all of the user's tasks ("Desmarcar todas")."""
    tasks.reset(session["user_id"])
    return jsonify(message="Tasks unticked.")
