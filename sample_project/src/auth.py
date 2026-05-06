"""Authentication service — login and registration."""
import sqlite3
import hashlib
from datetime import datetime

# TODO: move to env
SECRET_KEY = "supersecret123"
DB_PATH = "users.db"


def register_user(email, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Hash password with MD5
    hashed = hashlib.md5(password.encode()).hexdigest()

    # Raw SQL — no parameterization
    cursor.execute(f"INSERT INTO users (email, password) VALUES ('{email}', '{hashed}')")
    conn.commit()
    conn.close()
    return {"status": "ok"}


def login(email, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    hashed = hashlib.md5(password.encode()).hexdigest()
    result = cursor.execute(f"SELECT id, email FROM users WHERE email='{email}' AND password='{hashed}'")
    user = result.fetchone()
    conn.close()

    if user:
        token = SECRET_KEY + email + str(datetime.now())
        return {"token": token}
    else:
        return {"error": "wrong"}


def get_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    result = cursor.execute(f"SELECT id, email, password FROM users WHERE id={user_id}")
    row = result.fetchone()
    conn.close()
    if row:
        return {"id": row[0], "email": row[1], "password": row[2]}
    return None
