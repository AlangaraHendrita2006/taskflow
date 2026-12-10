import os
from datetime import timedelta

import psycopg
from psycopg.rows import dict_row
from psycopg.errors import UniqueViolation

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash


# Flask configuration
app = Flask(__name__)

app.config.update(
    SECRET_KEY=os.environ.get(
        "TASKFLOW_SECRET_KEY",
        "change-this-development-secret"
    ),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="None",
    SESSION_COOKIE_SECURE=True,
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
)


# CORS configuration
frontend_origins = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:5501",
    "http://localhost:5501",
]

render_frontend_url = os.environ.get("FRONTEND_URL", "")

if render_frontend_url:
    frontend_origins.append(render_frontend_url.rstrip("/"))

CORS(
    app,
    supports_credentials=True,
    origins=frontend_origins,
)


# PostgreSQL connection
DATABASE_URL = os.environ.get("DATABASE_URL")


def get_db():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL environment variable is missing")

    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
        sslmode="require"
    )


# Create database tables
def initialize_database():
    with get_db() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(40) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                user_id INTEGER NOT NULL REFERENCES users(id)
                    ON DELETE CASCADE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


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


# REGISTER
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
                """
                INSERT INTO users (username, email, password)
                VALUES (%s, %s, %s)
                """,
                (username, email, generate_password_hash(password))
            )

        return jsonify({
            "message": "Registration successful. Please login."
        }), 201

    except UniqueViolation:
        return jsonify({
            "error": "This email is already registered"
        }), 409


# LOGIN
@app.post("/api/login")
def login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({
            "error": "Email and password are required"
        }), 400

    with get_db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        ).fetchone()

    if user is None or not check_password_hash(user["password"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]

    return jsonify({
        "message": "Login successful",
        "username": user["username"],
        "email": user["email"]
    })


# CURRENT USER
@app.get("/api/me")
def me():

    user_id = current_user_id()

    if not user_id:
        return jsonify({"error": "Not logged in"}), 401

    with get_db() as conn:
        user = conn.execute(
            """
            SELECT id, username, email
            FROM users
            WHERE id = %s
            """,
            (user_id,)
        ).fetchone()

    if user is None:
        session.clear()
        return jsonify({"error": "User not found"}), 401

    return jsonify(user)


# LOGOUT
@app.post("/api/logout")
def logout():

    session.clear()

    return jsonify({
        "message": "Logged out successfully"
    })


# GET TASKS
@app.get("/api/tasks")
def get_tasks():

    error = login_required()

    if error:
        return error

    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, title, completed, created_at
            FROM tasks
            WHERE user_id = %s
            ORDER BY id DESC
            """,
            (current_user_id(),)
        ).fetchall()

    return jsonify([
        {
            **row,
            "created_at": row["created_at"].isoformat()
            if row["created_at"] else None
        }
        for row in rows
    ])


# ADD TASK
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
        return jsonify({
            "error": "Task must be 200 characters or less"
        }), 400

    with get_db() as conn:
        task = conn.execute(
            """
            INSERT INTO tasks (title, completed, user_id)
            VALUES (%s, 0, %s)
            RETURNING id
            """,
            (title, current_user_id())
        ).fetchone()

    return jsonify({
        "message": "Task added",
        "id": task["id"]
    }), 201


# UPDATE TASK
@app.put("/api/tasks/<int:task_id>")
def update_task(task_id):

    error = login_required()

    if error:
        return error

    data = request.get_json(silent=True) or {}

    completed = data.get("completed")

    if completed not in (0, 1, True, False):
        return jsonify({
            "error": "Completed must be true or false"
        }), 400

    with get_db() as conn:
        result = conn.execute(
            """
            UPDATE tasks
            SET completed = %s
            WHERE id = %s AND user_id = %s
            """,
            (int(bool(completed)), task_id, current_user_id())
        )

    if result.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({"message": "Task updated"})


# DELETE TASK
@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):

    error = login_required()

    if error:
        return error

    with get_db() as conn:
        result = conn.execute(
            """
            DELETE FROM tasks
            WHERE id = %s AND user_id = %s
            """,
            (task_id, current_user_id())
        )

    if result.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({"message": "Task deleted"})


if __name__ == "__main__":
    app.run(debug=True)