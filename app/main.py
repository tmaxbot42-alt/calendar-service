"""Сервер календаря: отдаёт сайт и обрабатывает API (заметки, вход/регистрация)."""
import os
from fastapi import FastAPI, Request, Response, HTTPException, Body
from fastapi.responses import FileResponse
from pydantic import BaseModel
from . import db

app = FastAPI(title="Календарь-сервис")
db.init_db()

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

COOKIE = "cal_session"

def current_user(request: Request) -> int:
    uid = db.get_user_by_token(request.cookies.get(COOKIE, ""))
    if not uid:
        raise HTTPException(401, "Необходимо войти")
    return uid

# ---------- страница ----------
@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))

# ---------- регистрация / вход ----------
class AuthBody(BaseModel):
    username: str
    password: str

def _bad_login():
    raise HTTPException(401, "Неверный логин или пароль")

@app.post("/api/register")
def register(body: AuthBody, response: Response):
    username = body.username.strip().lower()
    if not (3 <= len(username) <= 30) or not (4 <= len(body.password) <= 100):
        raise HTTPException(400, "Логин: от 3 символов, пароль: от 4")
    if db.get_db().execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
        raise HTTPException(400, "Такой логин уже занят")
    uid = db.create_user(username, body.password)
    token = db.create_session(uid)
    response.set_cookie(COOKIE, token, max_age=db.SESSION_DAYS * 86400, httponly=True, samesite="lax")
    return {"ok": True}

@app.post("/api/login")
def login(body: AuthBody, response: Response):
    uid = db.check_user(body.username.strip().lower(), body.password)
    if not uid:
        _bad_login()
    token = db.create_session(uid)
    response.set_cookie(COOKIE, token, max_age=db.SESSION_DAYS * 86400, httponly=True, samesite="lax")
    return {"ok": True}

@app.post("/api/logout")
def logout(request: Request, response: Response):
    db.delete_session(request.cookies.get(COOKIE, ""))
    response.delete_cookie(COOKIE)
    return {"ok": True}

@app.get("/api/me")
def me(request: Request):
    uid = db.get_user_by_token(request.cookies.get(COOKIE, ""))
    if not uid:
        raise HTTPException(401, "Необходимо войти")
    return {"ok": True}

# ---------- заметки ----------
class NoteBody(BaseModel):
    date: str
    title: str = ""
    text: str = ""
    color: str = "#3b82f6"

@app.get("/api/notes")
def get_notes(request: Request):
    return db.list_notes(current_user(request))

@app.post("/api/notes")
def post_note(body: NoteBody, request: Request):
    uid = current_user(request)
    nid = db.add_note(uid, body.date, body.title, body.text, body.color)
    return {"id": nid}

@app.put("/api/notes/{nid}")
def put_note(nid: int, body: NoteBody, request: Request):
    if not db.update_note(current_user(request), nid, body.date, body.title, body.text, body.color):
        raise HTTPException(404, "Заметка не найдена")
    return {"ok": True}

@app.delete("/api/notes/{nid}")
def del_note(nid: int, request: Request):
    if not db.delete_note(current_user(request), nid):
        raise HTTPException(404, "Заметка не найдена")
    return {"ok": True}
