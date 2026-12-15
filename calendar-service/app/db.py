"""База данных: SQLite, ноль настройки — файл data.db создаётся сам."""
import sqlite3, os, secrets, hashlib, time

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data.db")

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        pass_hash TEXT NOT NULL,
        salt TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS sessions(
        token TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        expires REAL NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS notes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        title TEXT NOT NULL DEFAULT '',
        text TEXT NOT NULL DEFAULT '',
        color TEXT NOT NULL DEFAULT '#3b82f6')""")
    conn.commit()
    conn.close()

# --- пароли ---
def hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()

def create_user(username: str, password: str):
    salt = secrets.token_hex(16)
    conn = get_db()
    try:
        cur = conn.execute("INSERT INTO users(username, pass_hash, salt) VALUES(?,?,?)",
                           (username, hash_password(password, salt), salt))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def check_user(username: str, password: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    if row and row["pass_hash"] == hash_password(password, row["salt"]):
        return row["id"]
    return None

# --- сессии (вход в аккаунт) ---
SESSION_DAYS = 30

def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn = get_db()
    conn.execute("INSERT INTO sessions(token, user_id, expires) VALUES(?,?,?)",
                 (token, user_id, time.time() + SESSION_DAYS * 86400))
    conn.commit()
    conn.close()
    return token

def get_user_by_token(token: str):
    if not token:
        return None
    conn = get_db()
    row = conn.execute("SELECT user_id, expires FROM sessions WHERE token=?", (token,)).fetchone()
    conn.close()
    if not row or row["expires"] < time.time():
        return None
    return row["user_id"]

def delete_session(token: str):
    conn = get_db()
    conn.execute("DELETE FROM sessions WHERE token=?", (token,))
    conn.commit()
    conn.close()

# --- заметки ---
def list_notes(user_id: int):
    conn = get_db()
    rows = conn.execute("SELECT id, date, title, text, color FROM notes WHERE user_id=? ORDER BY date, id", (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_note(user_id: int, date, title, text, color):
    conn = get_db()
    cur = conn.execute("INSERT INTO notes(user_id, date, title, text, color) VALUES(?,?,?,?,?)",
                       (user_id, date, title, text, color))
    conn.commit()
    nid = cur.lastrowid
    conn.close()
    return nid

def update_note(user_id: int, nid: int, date, title, text, color) -> bool:
    conn = get_db()
    cur = conn.execute("UPDATE notes SET date=?, title=?, text=?, color=? WHERE id=? AND user_id=?",
                       (date, title, text, color, nid, user_id))
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return ok

def delete_note(user_id: int, nid: int) -> bool:
    conn = get_db()
    cur = conn.execute("DELETE FROM notes WHERE id=? AND user_id=?", (nid, user_id))
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return ok
