from contextlib import asynccontextmanager
from pathlib import Path
import traceback

import psutil
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import FRONTEND_ORIGIN
from core.agent import run_agent
from core.auth import get_current_user, init_auth_db
from core.memory import (
    clear_history,
    create_session,
    delete_session,
    get_all_notes,
    get_recent_history,
    get_session_messages,
    get_sessions,
    init_db,
    log_message,
    remove_note,
    save_note,
    update_session_title,
)
from core.router import route_local_command
from core.stream_agent import stream_command_events
from routes.auth_routes import router as auth_router
from tools.web_agent import get_web_agent_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite tables and prime non-blocking CPU counter once at startup
    init_auth_db()
    init_db()
    psutil.cpu_percent(interval=None)
    yield


app = FastAPI(title="JARVIS Backend API", lifespan=lifespan)
app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SCREENSHOT_DIR = Path(__file__).resolve().parent / "screenshots"
SCREENSHOT_DIR.mkdir(exist_ok=True)

# Serves files at http://127.0.0.1:8000/screenshots/<filename>.png
app.mount("/screenshots", StaticFiles(directory=str(SCREENSHOT_DIR)), name="screenshots")


class CommandRequest(BaseModel):
    text: str
    session_id: int | None = None


class CommandResponse(BaseModel):
    reply: str
    action: str | None = None
    session_id: int | None = None


class NoteRequest(BaseModel):
    content: str


@app.get("/")
def root():
    return {"message": "JARVIS Backend API is running", "docs": "/docs"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/system")
def get_system_vitals():
    cpu = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory().percent
    bat = psutil.sensors_battery()

    return {
        "cpu": round(cpu, 1),
        "ram": round(ram, 1),
        "battery": round(bat.percent) if bat else None,
        "charging": bat.power_plugged if bat else False,
    }


@app.get("/api/screenshots")
def list_screenshots(current_user: dict = Depends(get_current_user)):
    files = sorted(
        [f.name for f in SCREENSHOT_DIR.glob("*.png")],
        reverse=True,
    )
    return {
        "screenshots": [
            {"name": name, "url": f"http://127.0.0.1:8000/screenshots/{name}"}
            for name in files
        ]
    }


# --- Chat History (Scoped by user_id) ---

@app.get("/api/history")
def fetch_history(current_user: dict = Depends(get_current_user)):
    return {"history": get_recent_history(limit=40, user_id=current_user["id"])}


@app.delete("/api/history")
def wipe_history(current_user: dict = Depends(get_current_user)):
    clear_history(user_id=current_user["id"])
    return {"message": "Chat history cleared"}


# --- ChatGPT-Style Sessions (Scoped by user_id) ---

@app.get("/api/sessions")
def list_sessions(current_user: dict = Depends(get_current_user)):
    return {"sessions": get_sessions(current_user["id"])}


@app.post("/api/sessions")
def start_new_session(current_user: dict = Depends(get_current_user)):
    return {"session": create_session(current_user["id"], title="New Chat")}


@app.get("/api/sessions/{session_id}/messages")
def fetch_session_messages(session_id: int, current_user: dict = Depends(get_current_user)):
    return {"messages": get_session_messages(session_id, current_user["id"])}


@app.delete("/api/sessions/{session_id}")
def remove_session(session_id: int, current_user: dict = Depends(get_current_user)):
    if not delete_session(session_id, current_user["id"]):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"message": "Session deleted"}


# --- Streaming & Standard Command Execution ---

@app.post("/api/command/stream")
async def command_stream(payload: CommandRequest, current_user: dict = Depends(get_current_user)):
    return StreamingResponse(
        stream_command_events(
            text=payload.text.strip(),
            user_id=current_user["id"],
            session_id=payload.session_id,
            user_api_key=current_user.get("gemini_api_key"),
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/command", response_model=CommandResponse)
def run_command(req: CommandRequest, current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    text = req.text.strip()
    session_id = req.session_id

    if session_id is None:
        session = create_session(user_id, title=text[:45])
        session_id = session["id"]
    else:
        update_session_title(session_id, user_id, title=text[:45])

    log_message("user", text, user_id=user_id, session_id=session_id)

    try:
        result = route_local_command(text, user_id=user_id) or run_agent(
            text,
            user_id=user_id,
            user_api_key=current_user.get("gemini_api_key"),
        )
        reply = result.get("reply", "Done.") if isinstance(result, dict) else str(result)
        action = result.get("action", "gemini") if isinstance(result, dict) else "gemini"
    except Exception as e:
        traceback.print_exc()
        reply = f"Error processing command: {e}"
        action = "error"

    log_message("jarvis", reply, action=action, user_id=user_id, session_id=session_id)
    return {"reply": reply, "action": action, "session_id": session_id}


# --- Notes (Scoped by user_id) ---

@app.get("/api/notes")
def fetch_notes(current_user: dict = Depends(get_current_user)):
    return {"notes": get_all_notes(user_id=current_user["id"])}


@app.post("/api/notes")
def create_note(req: NoteRequest, current_user: dict = Depends(get_current_user)):
    note_id = save_note(req.content, user_id=current_user["id"])
    return {"id": note_id, "message": "Note saved"}


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int, current_user: dict = Depends(get_current_user)):
    if not remove_note(note_id, user_id=current_user["id"]):
        raise HTTPException(status_code=404, detail="Note not found")
    return {"message": "Note deleted"}


# --- Autonomous Web Agent Status (Scoped by user_id) ---

@app.get("/api/agent/status")
def agent_status(current_user: dict = Depends(get_current_user)):
    return get_web_agent_status(user_id=current_user["id"])