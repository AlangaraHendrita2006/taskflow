import os
import sqlite3
from datetime import timedelta

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "..", "database", "taskflow.db")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("TASKFLOW_SECRET_KEY", "change-this-development-secret"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,  # Set True when deployed with HTTPS
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
)

CORS(
    app,
    supports_credentials=True,
    origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501",
    ],
)

os.makedirs(os.path.dirname(DATABASE), exist_ok=True)


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                user_id INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        # Safe migration for an older TaskFlow database
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(tasks)")]
        if "user_id" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER")
        if "created_at" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN created_at TEXT")


initialize_database()


def current_user_id():
    return session.get("user_id")


def login_required():
    if not current_user_id():
        return jsonify({"error": "Please login first"}), 401
    return None


@app.get("/")
def home():
    return jsonify({"message": "TaskFlow API is running"})


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not username or not email or not password:
        return jsonify({"error": "All fields are required"}), 400
    if len(username) > 40:
        return jsonify({"error": "Username must be 40 characters or less"}), 400
    if "@" not in email or len(email) > 120:
        return jsonify({"error": "Enter a valid email address"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
        return jsonify({"message": "Registration successful. Please login."}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "This email is already registered"}), 409


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

    if user is None or not check_password_hash(user["password"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    return jsonify({
        "message": "Login successful",
        "username": user["username"],
        "email": user["email"],
    })


@app.get("/api/me")
def me():
    user_id = current_user_id()
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401

    with get_db() as conn:
        user = conn.execute(
            "SELECT id, username, email FROM users WHERE id = ?", (user_id,)
        ).fetchone()

    if user is None:
        session.clear()
        return jsonify({"error": "User not found"}), 401
    return jsonify(dict(user))


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"})


@app.get("/api/tasks")
def get_tasks():
    error = login_required()
    if error:
        return error

    with get_db() as conn:
        rows = conn.execute(
            """SELECT id, title, completed, created_at
               FROM tasks WHERE user_id = ? ORDER BY id DESC""",
            (current_user_id(),),
        ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.post("/api/tasks")
def add_task():
    error = login_required()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return jsonify({"error": "Task title is required"}), 400
    if len(title) > 200:
        return jsonify({"error": "Task must be 200 characters or less"}), 400

    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, completed, user_id) VALUES (?, 0, ?)",
            (title, current_user_id()),
        )
        task_id = cursor.lastrowid
    return jsonify({"message": "Task added", "id": task_id}), 201


@app.put("/api/tasks/<int:task_id>")
def update_task(task_id):
    error = login_required()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    completed = data.get("completed")
    if completed not in (0, 1, True, False):
        return jsonify({"error": "Completed must be true or false"}), 400

    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE tasks SET completed = ? WHERE id = ? AND user_id = ?",
            (int(bool(completed)), task_id, current_user_id()),
        )
    if cursor.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"message": "Task updated"})


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    error = login_required()
    if error:
        return error

    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, current_user_id()),
        )
    if cursor.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"message": "Task deleted"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
