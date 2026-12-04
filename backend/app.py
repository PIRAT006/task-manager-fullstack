import os
import sqlite3
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

from models import DEFAULT_DATABASE, initialize_database, row_to_dict, transaction


ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

app = Flask(
    __name__,
    static_folder=str(ROOT_DIR / "frontend"),
    static_url_path="",
)
app.config["DATABASE"] = os.environ.get("DATABASE_PATH", str(DEFAULT_DATABASE))
ALLOWED_STATUSES = {"todo", "in_progress", "done"}
ALLOWED_PRIORITIES = {"low", "medium", "high"}
TASK_FIELDS = {"title", "description", "status", "priority", "due_date", "category_id"}


def error(message, status_code):
    return jsonify({"error": message}), status_code


def parse_task_payload(payload, partial=False):
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")

    unknown = set(payload) - TASK_FIELDS
    if unknown:
        raise ValueError(f"Unknown field: {sorted(unknown)[0]}.")

    required = {"title", "status", "priority", "category_id"}
    if not partial:
        missing = required - set(payload)
        if missing:
            raise ValueError(f"Missing required field: {sorted(missing)[0]}.")

    values = {}
    for field in TASK_FIELDS & set(payload):
        value = payload[field]
        if field in {"title", "description", "status", "priority", "due_date"}:
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{field.replace('_', ' ').capitalize()} must be text.")
            if isinstance(value, str):
                value = value.strip()
        if field == "title":
            if not value:
                raise ValueError("Title is required.")
            if len(value) > 120:
                raise ValueError("Title must be 120 characters or fewer.")
        elif field == "description":
            value = value or ""
            if len(value) > 2000:
                raise ValueError("Description must be 2000 characters or fewer.")
        elif field == "status":
            if value not in ALLOWED_STATUSES:
                raise ValueError("Status must be todo, in_progress, or done.")
        elif field == "priority":
            if value not in ALLOWED_PRIORITIES:
                raise ValueError("Priority must be low, medium, or high.")
        elif field == "due_date":
            if value:
                try:
                    date.fromisoformat(value)
                except ValueError as exc:
                    raise ValueError("Due date must use YYYY-MM-DD format.") from exc
            else:
                value = None
        elif field == "category_id":
            if isinstance(value, bool):
                raise ValueError("Category must be a valid ID.")
            try:
                value = int(value)
            except (TypeError, ValueError) as exc:
                raise ValueError("Category must be a valid ID.") from exc
            if value < 1:
                raise ValueError("Category must be a valid ID.")
        values[field] = value
    return values


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin")
    configured = os.environ.get("FRONTEND_ORIGINS", "")
    allowed_origins = {item.strip() for item in configured.split(",") if item.strip()}
    if origin and (
        origin in allowed_origins
        or origin.startswith("http://localhost:")
        or origin.startswith("http://127.0.0.1:")
    ):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
    return response


@app.route("/api/<path:unused>", methods=["OPTIONS"])
def options(unused):
    return "", 204


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/categories")
def list_categories():
    with transaction(app.config["DATABASE"]) as connection:
        rows = connection.execute(
            """SELECT c.id, c.name, c.color, COUNT(t.id) AS task_count
               FROM categories c LEFT JOIN tasks t ON t.category_id = c.id
               GROUP BY c.id ORDER BY c.name"""
        ).fetchall()
    return jsonify([row_to_dict(row) for row in rows])


@app.get("/api/tasks")
def list_tasks():
    clauses = []
    parameters = []
    status = request.args.get("status")
    category_id = request.args.get("category_id")
    search = request.args.get("search", "").strip()
    if status:
        if status not in ALLOWED_STATUSES:
            return error("Invalid status filter.", 400)
        clauses.append("t.status = ?")
        parameters.append(status)
    if category_id:
        try:
            parameters.append(int(category_id))
        except ValueError:
            return error("Invalid category filter.", 400)
        clauses.append("t.category_id = ?")
    if search:
        clauses.append("(t.title LIKE ? OR t.description LIKE ?)")
        parameters.extend([f"%{search}%", f"%{search}%"])
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    with transaction(app.config["DATABASE"]) as connection:
        rows = connection.execute(
            """SELECT t.*, c.name AS category_name, c.color AS category_color
               FROM tasks t JOIN categories c ON c.id = t.category_id"""
            + where
            + " ORDER BY CASE t.status WHEN 'in_progress' THEN 0 WHEN 'todo' THEN 1 ELSE 2 END, t.due_date IS NULL, t.due_date, t.id DESC",
            parameters,
        ).fetchall()
    return jsonify([row_to_dict(row) for row in rows])


@app.get("/api/tasks/<int:task_id>")
def get_task(task_id):
    with transaction(app.config["DATABASE"]) as connection:
        row = connection.execute(
            """SELECT t.*, c.name AS category_name, c.color AS category_color
               FROM tasks t JOIN categories c ON c.id = t.category_id
               WHERE t.id = ?""",
            (task_id,),
        ).fetchone()
    if row is None:
        return error("Task not found.", 404)
    return jsonify(row_to_dict(row))


@app.post("/api/tasks")
def create_task():
    try:
        values = parse_task_payload(request.get_json(silent=True))
    except ValueError as exc:
        return error(str(exc), 400)
    fields = list(values)
    with transaction(app.config["DATABASE"]) as connection:
        try:
            cursor = connection.execute(
                f"INSERT INTO tasks ({', '.join(fields)}) VALUES ({', '.join('?' for _ in fields)})",
                [values[field] for field in fields],
            )
        except sqlite3.IntegrityError as exc:
            return error("The selected category does not exist.", 400)
        task_id = cursor.lastrowid
    with transaction(app.config["DATABASE"]) as connection:
        row = connection.execute(
            """SELECT t.*, c.name AS category_name, c.color AS category_color
               FROM tasks t JOIN categories c ON c.id = t.category_id WHERE t.id = ?""",
            (task_id,),
        ).fetchone()
    return jsonify(row_to_dict(row)), 201


def update_task_record(task_id, partial):
    try:
        values = parse_task_payload(request.get_json(silent=True), partial=partial)
    except ValueError as exc:
        return error(str(exc), 400)
    if not values:
        return error("Provide at least one task field to update.", 400)
    assignments = ", ".join(f"{field} = ?" for field in values)
    with transaction(app.config["DATABASE"]) as connection:
        try:
            cursor = connection.execute(
                f"UPDATE tasks SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                [*values.values(), task_id],
            )
        except sqlite3.IntegrityError:
            return error("The selected category does not exist.", 400)
        if cursor.rowcount == 0:
            return error("Task not found.", 404)
        row = connection.execute(
            """SELECT t.*, c.name AS category_name, c.color AS category_color
               FROM tasks t JOIN categories c ON c.id = t.category_id WHERE t.id = ?""",
            (task_id,),
        ).fetchone()
    return jsonify(row_to_dict(row))


@app.put("/api/tasks/<int:task_id>")
def replace_task(task_id):
    return update_task_record(task_id, partial=False)


@app.patch("/api/tasks/<int:task_id>")
def patch_task(task_id):
    return update_task_record(task_id, partial=True)


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    with transaction(app.config["DATABASE"]) as connection:
        cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    if cursor.rowcount == 0:
        return error("Task not found.", 404)
    return jsonify({"message": "Task deleted."})


@app.get("/api/summary")
def summary():
    with transaction(app.config["DATABASE"]) as connection:
        totals = connection.execute(
            """SELECT COUNT(*) AS total,
                      SUM(status = 'todo') AS todo,
                      SUM(status = 'in_progress') AS in_progress,
                      SUM(status = 'done') AS done
               FROM tasks"""
        ).fetchone()
        upcoming = connection.execute(
            """SELECT t.id, t.title, t.status, t.priority, t.due_date,
                      c.name AS category_name, c.color AS category_color
               FROM tasks t JOIN categories c ON c.id = t.category_id
               WHERE t.due_date >= date('now') AND t.status != 'done'
               ORDER BY t.due_date LIMIT 5"""
        ).fetchall()
    return jsonify({
        **{key: totals[key] or 0 for key in ("total", "todo", "in_progress", "done")},
        "upcoming": [row_to_dict(row) for row in upcoming],
    })


@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.errorhandler(404)
def not_found(_exception):
    if request.path.startswith("/api/"):
        return error("API route not found.", 404)
    return error("Page not found.", 404)


initialize_database(app.config["DATABASE"])


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
