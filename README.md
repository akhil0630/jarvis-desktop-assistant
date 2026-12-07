# J.A.R.V.I.S — Local-First Desktop AI Voice Assistant

A full-stack Windows voice assistant built with **React + Vite** and **Python FastAPI**. Core desktop commands execute locally with **zero API quota** via a deterministic command router, while conversational and open-ended queries fall back to the **Gemini API**.

## Architecture

- **Frontend (`jarvis-frontend/`):** React + Vite HUD with Web Speech API (STT/TTS), animated voice orb, persistent Command Log, and live OS telemetry.
- **Backend (`jarvis-backend/`):** FastAPI + Uvicorn server on port `8000` with a local regex router (`core/router.py`), SQLite persistence (`jarvis.db`), and modular tool packages (`tools/`).

## Features

1. **Zero-Quota Local Router:** Instant execution for system, media, notes, briefings, desktop, file, and routine commands.
2. **Live System Vitals HUD:** Real-time CPU, RAM, and battery polling via `psutil` (`/api/system`).
3. **Media & Volume Controls:** Play/pause, next/previous track, mute, and percentage-based Windows volume.
4. **Persistent Memory & Notes:** Local SQLite storage for chat history (`/api/history`) and voice notes (`/api/notes`).
5. **Weather & News Briefings:** Live weather (`wttr.in`) and Google News RSS headlines with a combined Daily Briefing.
6. **Screenshots & Clipboard:** Full-screen and website-specific screenshots saved to Windows Pictures\Screenshots, plus clipboard read/write.
7. **Power, Timers & Desktop Automation:** Lock/Sleep PC, background voice countdown timers, mouse/keyboard control, custom hotkeys, and app/window management.
8. **File Search & Workspaces:** Fast local file/folder search (`os.scandir`) and one-command coding/study workspace launches.
9. **Multi-Step Voice Routines:** Chained macros including *Study Mode*, *Coding Mode*, *Focus Mode*, and *Morning Routine*.

## Setup & Run

### 1. Backend
```powershell
cd jarvis-backend
pip install -r requirements.txt