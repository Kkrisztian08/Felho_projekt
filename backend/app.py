import os
import time
import socket
import psycopg2
from flask import Flask, request, jsonify

app = Flask(__name__)

def get_db_password():
    secret_path = os.environ.get("POSTGRES_PASSWORD_FILE", "/run/secrets/db_password")
    if os.path.exists(secret_path):
        with open(secret_path, "r") as f:
            return f.read().strip()
    return os.environ.get("POSTGRES_PASSWORD", "fallback")

def get_db_connection():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        database=os.environ.get("DB_NAME", "tododb"),
        user=os.environ.get("DB_USER", "todouser"),
        password=get_db_password()
    )

def init_db():
    for _ in range(10):
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id SERIAL PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
            cur.close()
            conn.close()
            return
        except Exception:
            time.sleep(2)

init_db()

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "container": socket.gethostname()}), 200

@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, title, created_at FROM tasks ORDER BY id DESC;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    tasks = [{"id": r[0], "title": r[1], "created_at": r[2].strftime("%Y-%m-%d %H:%M:%S")} for r in rows]
    return jsonify({"served_by_container": socket.gethostname(), "tasks": tasks})

@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.get_json()
    if not data or not data.get("title", "").strip():
        return jsonify({"error": "Üres szöveg"}), 400
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO tasks (title) VALUES (%s) RETURNING id;", (data["title"].strip(),))
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"id": new_id, "served_by_container": socket.gethostname()}), 201
