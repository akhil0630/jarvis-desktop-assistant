import traceback
import psutil
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import FRONTEND_ORIGIN
from core.brain import process_command
from core.router import route_local_command
from core.memory import (
    init_db,
    log_message,
    get_recent_history,
    clear_history,
    get_all_notes,
)

# Initialize SQLite tables and prime non-blocking CPU counter once at startup
init_db()
psutil.cpu_percent(interval=None)

app = FastAPI(title="JARVIS Backend API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CommandRequest(BaseModel):
    text: str


class CommandResponse(BaseModel):
    reply: str
    action: str | None = None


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


@app.get("/api/history")
def fetch_history():
    return {"messages": get_recent_history()}


@app.delete("/api/history")
def wipe_history():
    clear_history()
    return {"status": "cleared"}


@app.get("/api/notes")
def fetch_notes():
    return {"notes": get_all_notes()}


@app.post("/api/command", response_model=CommandResponse)
def run_command(req: CommandRequest):
    cleaned = req.text.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Command text cannot be empty.")

    try:
        log_message("user", cleaned)

        # 1. Try zero-quota local router first
        local_result = route_local_command(cleaned)
        if local_result is not None:
            log_message("jarvis", local_result["reply"], local_result.get("action"))
            return local_result

        # 2. Fall back to Gemini for complex or conversational queries
        result = process_command(cleaned)
        log_message("jarvis", result["reply"], result.get("action"))
        return result
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Brain error: {e}")