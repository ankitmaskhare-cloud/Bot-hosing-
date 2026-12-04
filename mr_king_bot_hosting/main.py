import os, json, sqlite3
from pathlib import Path
from typing import Optional
import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(APP_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "hosting.sqlite3"
PANEL_KEY = os.getenv("PANEL_ACCESS_KEY", "")
FERNET_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")
fernet = Fernet(FERNET_KEY.encode()) if FERNET_KEY else None

app = FastAPI(title="MR KING BOT HOSTING", version="0.1.0")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS bots (
            id TEXT PRIMARY KEY, token_enc TEXT NOT NULL, bot_name TEXT NOT NULL,
            username TEXT NOT NULL, code TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Verified - not running',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
init_db()

def guard(x_panel_key: Optional[str]):
    if not PANEL_KEY:
        raise HTTPException(503, "Set PANEL_ACCESS_KEY in Render environment before using the panel.")
    if x_panel_key != PANEL_KEY:
        raise HTTPException(401, "Invalid panel access key.")

class VerifyRequest(BaseModel):
    token: str = Field(min_length=20, max_length=300)

class CodeRequest(BaseModel):
    code: str = Field(max_length=100000)

class ActionRequest(BaseModel):
    action: str

@app.get("/")
def home():
    return FileResponse(APP_DIR / "static" / "index.html")

@app.get("/api/health")
def health():
    return {"ok": True, "service": "MR KING BOT HOSTING", "version": "0.1.0"}

@app.post("/api/verify-token")
async def verify_token(body: VerifyRequest, x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    async with httpx.AsyncClient(timeout=12) as client:
        try:
            r = await client.get(f"https://api.telegram.org/bot{body.token}/getMe")
            data = r.json()
        except Exception:
            raise HTTPException(502, "Telegram API could not be reached.")
    if not data.get("ok"):
        raise HTTPException(400, "Telegram rejected this token. Check it in BotFather.")
    if not fernet:
        raise HTTPException(503, "TOKEN_ENCRYPTION_KEY is missing or invalid on the server.")
    bot = data["result"]
    import uuid
    bot_id = uuid.uuid4().hex[:12]
    with db() as con:
        con.execute(
            "INSERT INTO bots(id, token_enc, bot_name, username) VALUES(?,?,?,?)",
            (bot_id, fernet.encrypt(body.token.encode()).decode(),
             bot.get("first_name", "Telegram Bot"), bot.get("username", ""))
        )
    return {"id": bot_id, "name": bot.get("first_name", "Telegram Bot"),
            "username": bot.get("username", ""), "status": "Verified - not running"}

@app.get("/api/bots")
def list_bots(x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    with db() as con:
        rows = con.execute("SELECT id,bot_name,username,status,created_at,code FROM bots ORDER BY created_at DESC").fetchall()
    return [dict(r) | {"code_length": len(r["code"])} for r in rows]

@app.get("/api/bots/{bot_id}")
def get_bot(bot_id: str, x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    with db() as con:
        row = con.execute("SELECT id,bot_name,username,status,code,created_at FROM bots WHERE id=?", (bot_id,)).fetchone()
    if not row: raise HTTPException(404, "Bot not found.")
    return dict(row)

@app.put("/api/bots/{bot_id}/code")
def save_code(bot_id: str, body: CodeRequest, x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    with db() as con:
        cur = con.execute("UPDATE bots SET code=? WHERE id=?", (body.code, bot_id))
        if cur.rowcount == 0: raise HTTPException(404, "Bot not found.")
    return {"ok": True, "message": "Code saved. It has NOT been executed."}

@app.post("/api/bots/{bot_id}/action")
def bot_action(bot_id: str, body: ActionRequest, x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    # Safe starter limitation: arbitrary Python code execution is intentionally disabled.
    # A proper isolated worker/container service must be added before enabling custom code.
    if body.action not in ("start", "stop", "restart"):
        raise HTTPException(400, "Unknown action.")
    with db() as con:
        row = con.execute("SELECT id FROM bots WHERE id=?", (bot_id,)).fetchone()
        if not row: raise HTTPException(404, "Bot not found.")
        con.execute("UPDATE bots SET status=? WHERE id=?",
                    ("Ready for isolated worker (not running)" if body.action != "stop" else "Stopped", bot_id))
    return {"ok": True, "status": "Stopped" if body.action == "stop" else "Ready for isolated worker (not running)",
            "message": "This starter does not execute user-supplied Python. Add a sandboxed worker before running custom code."}

@app.delete("/api/bots/{bot_id}")
def delete_bot(bot_id: str, x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    with db() as con:
        cur = con.execute("DELETE FROM bots WHERE id=?", (bot_id,))
        if cur.rowcount == 0: raise HTTPException(404, "Bot not found.")
    return {"ok": True}

@app.get("/api/logs")
def logs(x_panel_key: Optional[str] = Header(default=None)):
    guard(x_panel_key)
    return {"lines": ["MR KING service initialized.", "Token verification uses Telegram getMe.",
                      "Custom Python execution is disabled until an isolated worker is configured."]}
