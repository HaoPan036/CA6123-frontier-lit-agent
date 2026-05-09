import sqlite3
import sys
import io
import contextlib
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from unittest.mock import patch

# Attempt to import existing main.py
try:
    import main as agent_main
except ImportError:
    agent_main = None

app = FastAPI()

# -------------------------------------------------------------------
# Database Initialization
# -------------------------------------------------------------------
DB_PATH = Path("data/web_ui.sqlite")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT DEFAULT 'New Chat',
                is_pinned BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                role TEXT,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(chat_id) REFERENCES chats(id) ON DELETE CASCADE
            )
        """)
        conn.commit()

init_db()

# -------------------------------------------------------------------
# Data Model Definition
# -------------------------------------------------------------------
class MessageRequest(BaseModel):
    content: str

# -------------------------------------------------------------------
# Core Logic: Non-intrusive wrapper to run main.py
# -------------------------------------------------------------------
def run_agent_task(query: str) -> str:
    if not agent_main:
        return "[Error] main.py not found. Please ensure main.py exists in the current directory."
    
    # Intercept standard output so that prints from the original code can be captured and returned to the frontend
    output = io.StringIO()
    # Mock command-line arguments
    mock_argv = ['main.py', query]
    
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        with patch.object(sys, 'argv', mock_argv):
            try:
                # Call original entry point logic
                agent_main.main()
            except Exception as e:
                return f"Agent execution encountered an exception: {str(e)}\n\nPartial output:\n{output.getvalue()}"
                
    result = output.getvalue().strip()
    return result if result else "Agent execution completed, but returned no output."

# -------------------------------------------------------------------
# API Routes
# -------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/chats")
def get_chats():
    with get_db() as conn:
        # Pinned chats at the top, followed by chronological order (descending)
        chats = conn.execute("SELECT * FROM chats ORDER BY is_pinned DESC, created_at DESC").fetchall()
        return [dict(chat) for chat in chats]

@app.post("/api/chats")
def create_chat():
    with get_db() as conn:
        cursor = conn.execute("INSERT INTO chats DEFAULT VALUES")
        conn.commit()
        return {"id": cursor.lastrowid, "title": "New Chat", "is_pinned": 0}

@app.get("/api/chats/{chat_id}")
def get_chat_messages(chat_id: int):
    with get_db() as conn:
        messages = conn.execute("SELECT role, content FROM messages WHERE chat_id = ? ORDER BY id ASC", (chat_id,)).fetchall()
        return [dict(msg) for msg in messages]

@app.post("/api/chats/{chat_id}/messages")
def send_message(chat_id: int, request: MessageRequest):
    with get_db() as conn:
        # 1. Check if this is the first message, and if so, update the Chat title
        count = conn.execute("SELECT COUNT(*) FROM messages WHERE chat_id = ?", (chat_id,)).fetchone()[0]
        if count == 0:
            title = request.content[:20] + "..." if len(request.content) > 20 else request.content
            conn.execute("UPDATE chats SET title = ? WHERE id = ?", (title, chat_id))
        
        # 2. Insert user message
        conn.execute("INSERT INTO messages (chat_id, role, content) VALUES (?, 'user', ?)", (chat_id, request.content))
        conn.commit()

    # 3. Call the multi-agent literature search core logic
    bot_response = run_agent_task(request.content)

    with get_db() as conn:
        # 4. Insert the system's return result
        conn.execute("INSERT INTO messages (chat_id, role, content) VALUES (?, 'bot', ?)", (chat_id, bot_response))
        conn.commit()

    return {"role": "bot", "content": bot_response}

@app.delete("/api/chats/{chat_id}")
def delete_chat(chat_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
        conn.commit()
    return {"status": "success"}

@app.put("/api/chats/{chat_id}/pin")
def toggle_pin_chat(chat_id: int):
    with get_db() as conn:
        current_status = conn.execute("SELECT is_pinned FROM chats WHERE id = ?", (chat_id,)).fetchone()
        if not current_status:
            raise HTTPException(status_code=404, detail="Chat not found")
        
        new_status = 0 if current_status[0] else 1
        conn.execute("UPDATE chats SET is_pinned = ? WHERE id = ?", (new_status, chat_id))
        conn.commit()
        return {"is_pinned": new_status}