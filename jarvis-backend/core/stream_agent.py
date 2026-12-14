import asyncio
import json
from typing import AsyncGenerator

from core.agent import run_agent
from core.memory import create_session, log_message, update_session_title
from core.router import route_local_command


def _sse(event_type: str, payload: dict) -> str:
    """Formats a dictionary as a Server-Sent Event frame."""
    return f"data: {json.dumps({'type': event_type, **payload})}\n\n"


async def stream_command_events(
    text: str,
    user_id: int,
    session_id: int | None = None,
    user_api_key: str | None = None,
) -> AsyncGenerator[str, None]:
    """Yields real-time telemetry events while executing a local or agentic command."""
    yield _sse("status", {"message": "Analyzing command..."})

    # Ensure a valid chat session exists and log the user's message
    if session_id is None:
        session = await asyncio.to_thread(create_session, user_id, text[:45])
        session_id = session["id"]
    else:
        await asyncio.to_thread(update_session_title, session_id, user_id, text[:45])

    await asyncio.to_thread(log_message, "user", text, None, user_id, session_id)

    # 1. Check zero-quota local router first
    try:
        local_result = await asyncio.to_thread(route_local_command, text, user_id)
    except Exception as exc:
        yield _sse("error", {"message": f"Local tool error: {str(exc)}"})
        return

    if local_result:
        reply = local_result.get("reply", "Done.")
        action = local_result.get("action", "local")
        await asyncio.to_thread(log_message, "jarvis", reply, action, user_id, session_id)

        yield _sse("tool_done", {"tool": "local_router", "message": "Executed locally"})
        yield _sse("final", {**local_result, "session_id": session_id})
        return

    # 2. Hand off to Gemini Agentic Core in a worker thread
    yield _sse("status", {"message": "Engaging Gemini agent..."})
    try:
        result = await asyncio.to_thread(run_agent, text, user_id, user_api_key)

        reply = result.get("reply", "Done.")
        action = result.get("action", "gemini")

        if action.startswith("agent:"):
            for tool_name in action.replace("agent:", "").split(","):
                if tool_name:
                    yield _sse(
                        "tool_done",
                        {"tool": tool_name, "message": f"Completed {tool_name}"},
                    )

        await asyncio.to_thread(log_message, "jarvis", reply, action, user_id, session_id)
        yield _sse("final", {**result, "session_id": session_id})
    except Exception as exc:
        yield _sse("error", {"message": f"Agent error: {str(exc)}"})