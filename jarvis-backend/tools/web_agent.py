import json
import os
import queue
import threading
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from playwright.sync_api import sync_playwright

load_dotenv()

from core.llm import generate_with_fallback

BASE_PROFILE_DIR = Path(__file__).resolve().parent.parent / "browser_profile"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
AGENT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

AGENT_MODELS = list(
    dict.fromkeys(
        [
            AGENT_MODEL,
            "gemini-3.5-flash-lite",
            "gemini-3.6-flash",
            "gemini-3.1-flash-lite",
            "gemini-3.8-flash",
        ]
    )
)

_default_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
_user_clients: dict[str, genai.Client] = {}
_client_lock = threading.Lock()

# Per-user task queues so each account has its own persistent Chromium window & thread
_user_queues: dict[int, queue.Queue[tuple[str, str | None]]] = {}
_worker_lock = threading.Lock()

# JavaScript injected into any webpage to tag clickable/typable elements with IDs
DOM_TAGGER_JS = """
() => {
  document.querySelectorAll('[data-jarvis-id]').forEach(el => el.removeAttribute('data-jarvis-id'));
  const selectors = 'a, button, input, textarea, [role="button"], [role="link"], [role="textbox"], [role="searchbox"], [contenteditable="true"]';
  const nodes = Array.from(document.querySelectorAll(selectors));

  // Also include styled div/span elements that act as Add to Cart / Buy / Play buttons
  const extraNodes = Array.from(document.querySelectorAll('div, span')).filter(el => {
    if (el.children.length > 2) return false;
    const txt = (el.innerText || '').trim();
    return /^(add to cart|go to cart|buy now|add to bag|play)$/i.test(txt);
  });

  const allNodes = [...extraNodes, ...nodes];
  const seen = new Set();
  const items = [];
  let id = 1;

  for (const el of allNodes) {
    if (seen.has(el)) continue;
    seen.add(el);

    const rect = el.getBoundingClientRect();
    if (rect.width < 5 || rect.height < 5) continue;
    const style = window.getComputedStyle(el);
    if (style.visibility === 'hidden' || style.display === 'none' || style.opacity === '0') continue;

    const label = (
      el.getAttribute('aria-label') ||
      el.getAttribute('placeholder') ||
      el.innerText ||
      el.getAttribute('value') ||
      el.getAttribute('title') ||
      el.getAttribute('name') ||
      ''
    ).replace(/\\s+/g, ' ').trim().slice(0, 80);

    if (!label && el.tagName !== 'INPUT') continue;

    el.setAttribute('data-jarvis-id', String(id));
    items.push({
      id,
      tag: el.tagName.toLowerCase(),
      type: el.getAttribute('type') || '',
      label
    });
    id++;
    if (items.length >= 180) break;
  }
  return items;
}
"""

SYSTEM_PROMPT = """
You are JARVIS's autonomous browser control agent.
Given a user's goal, the current page URL, past actions, and a list of visible interactive elements with numeric IDs, decide the SINGLE next action.

Respond ONLY with valid JSON matching this schema:
{
  "action": "goto" | "click" | "type" | "press" | "scroll" | "wait" | "done",
  "url": "https://... (only for goto)",
  "element_id": 12,
  "text": "text to type (only for type)",
  "key": "Enter (only for press)",
  "submit": true,
  "reason": "brief explanation of this step"
}

Rules:
1. If you are on a blank page or wrong site, use "goto" to navigate directly to the best starting URL (e.g., https://open.spotify.com, https://www.flipkart.com, https://www.youtube.com).
2. For "type", set "submit": true if pressing Enter should trigger a search right away.
3. Close login/cookie popups if they block the goal.
4. Once the final goal is achieved (e.g., song is playing or item is added to cart), return {"action": "done", "reason": "..."}.
5. Never complete financial payments or enter passwords automatically.
"""

_state_lock = threading.Lock()
_DEFAULT_STATE = {
    "status": "idle",       # "idle" | "running"
    "goal": "",
    "step": 0,
    "last_action": "Standing by.",
}
_user_states: dict[int, dict] = {}


def _get_client(user_api_key: str | None = None) -> genai.Client | None:
    key = (user_api_key or "").strip()
    if not key:
        return _default_client

    with _client_lock:
        if key not in _user_clients:
            _user_clients[key] = genai.Client(api_key=key)
        return _user_clients[key]


def _set_state(user_id: int, **kwargs) -> None:
    with _state_lock:
        state = _user_states.setdefault(user_id, dict(_DEFAULT_STATE))
        state.update(kwargs)


def get_web_agent_status(user_id: int = 1) -> dict:
    """Returns the current live status of the autonomous browser agent for a user."""
    with _state_lock:
        return dict(_user_states.get(user_id, _DEFAULT_STATE))


def _parse_json_decision(raw_text: str | None) -> dict:
    """Safely parses JSON output from Gemini, stripping markdown fences if present."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    if not text:
        return {"action": "done", "reason": "Empty model response."}
    return json.loads(text)


def _ask_gemini_next_step(
    goal: str,
    url: str,
    elements: list[dict],
    history: list[str],
    user_api_key: str | None = None,
) -> dict:
    client = _get_client(user_api_key)
    if not client:
        return {"action": "done", "reason": "GEMINI_API_KEY is not configured."}

    elements_text = "\n".join(
        f"[{e['id']}] <{e['tag']}{' ' + e['type'] if e['type'] else ''}> {e['label']}"
        for e in elements
    )
    prompt = (
        f"USER GOAL: {goal}\n"
        f"CURRENT URL: {url}\n"
        f"PAST STEPS: {history[-6:]}\n\n"
        f"INTERACTIVE ELEMENTS ON SCREEN:\n{elements_text or '(none visible yet)'}"
    )

    response = generate_with_fallback(
        client=client,
        models=AGENT_MODELS,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )
    return _parse_json_decision(response.text)


def _execute_goal(
    context,
    goal: str,
    user_id: int,
    user_api_key: str | None = None,
    max_steps: int = 12,
) -> None:
    page = context.pages[-1] if context.pages else context.new_page()
    history: list[str] = []

    print(f"[WEB AGENT] Starting autonomous goal (user={user_id}): {goal}")
    _set_state(user_id, status="running", goal=goal, step=0, last_action="Starting browser task...")

    try:
        for step in range(1, max_steps + 1):
            # Always track the most recently opened tab (e.g., Flipkart product pages)
            if context.pages:
                page = context.pages[-1]
                page.bring_to_front()

            try:
                page.wait_for_load_state("domcontentloaded", timeout=5000)
                page.wait_for_timeout(1200)
            except Exception:
                pass

            try:
                elements = page.evaluate(DOM_TAGGER_JS)
            except Exception:
                elements = []

            try:
                decision = _ask_gemini_next_step(
                    goal, page.url, elements, history, user_api_key=user_api_key
                )
            except Exception as e:
                print(f"[WEB AGENT] Gemini decision error (user={user_id}): {e}")
                _set_state(user_id, last_action=f"Stopped: {str(e)[:80]}")
                break

            action = decision.get("action", "done")
            reason = decision.get("reason", "")
            print(f"[WEB AGENT] User {user_id} Step {step}: {action} -> {reason}")
            history.append(f"{step}. {action}: {reason}")
            _set_state(
                user_id,
                status="running",
                goal=goal,
                step=step,
                last_action=f"{action}: {reason}",
            )

            if action == "done":
                break

            try:
                if action == "goto" and decision.get("url"):
                    page.goto(decision["url"], wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(2000)

                elif action == "click" and decision.get("element_id"):
                    loc = page.locator(f"[data-jarvis-id='{decision['element_id']}']").first
                    loc.scroll_into_view_if_needed(timeout=3000)
                    try:
                        loc.click(timeout=5000)
                    except Exception:
                        # Fallback if a sticky header or overlay intercepts the pointer
                        loc.click(force=True, timeout=5000)
                    page.wait_for_timeout(2000)

                elif action == "type" and decision.get("element_id"):
                    loc = page.locator(f"[data-jarvis-id='{decision['element_id']}']").first
                    loc.click(timeout=5000)
                    loc.fill(decision.get("text", ""), timeout=5000)
                    if decision.get("submit"):
                        loc.press("Enter")
                    page.wait_for_timeout(2000)

                elif action == "press":
                    page.keyboard.press(decision.get("key", "Enter"))
                    page.wait_for_timeout(1500)

                elif action == "scroll":
                    page.mouse.wheel(0, 600)
                    page.wait_for_timeout(1000)

                elif action == "wait":
                    page.wait_for_timeout(2500)

            except Exception as e:
                print(f"[WEB AGENT] User {user_id} Step {step} action failed: {e}")
                history.append(f"Error on step {step}: {str(e)[:80]}")
    finally:
        _set_state(user_id, status="idle", last_action=f"Finished: {goal}")


def _launch_user_context(p, user_profile_dir: Path):
    user_profile_dir.mkdir(parents=True, exist_ok=True)
    return p.chromium.launch_persistent_context(
        user_data_dir=str(user_profile_dir),
        headless=False,
        viewport={"width": 1280, "height": 800},
        args=["--disable-blink-features=AutomationControlled"],
    )


def _browser_worker(user_id: int, task_queue: queue.Queue[tuple[str, str | None]]) -> None:
    """Persistent per-user Playwright worker so the browser & audio stay open after tasks finish."""
    user_profile_dir = BASE_PROFILE_DIR / f"user_{user_id}"

    with sync_playwright() as p:
        context = _launch_user_context(p, user_profile_dir)

        while True:
            goal, user_api_key = task_queue.get()
            try:
                # Reopen Chromium automatically if the user manually closed the window
                try:
                    if not context.pages:
                        context.new_page()
                except Exception:
                    context = _launch_user_context(p, user_profile_dir)

                _execute_goal(context, goal, user_id=user_id, user_api_key=user_api_key)
            except Exception as e:
                print(f"[WEB AGENT] User {user_id} unexpected error: {e}")
            finally:
                task_queue.task_done()


def run_web_agent(goal: str, user_id: int = 1, user_api_key: str | None = None) -> str:
    """
    Launches JARVIS's autonomous browser agent to perform multi-step tasks on any website
    using an isolated, persistent Chromium profile for the current user.

    Do NOT call this for general knowledge questions, coding help, or definitions—answer those directly.

    Args:
        goal: The complete natural-language web task for the browser agent to execute.
        user_id: The authenticated user's ID for isolated browser profile persistence.
        user_api_key: Optional per-user Gemini API key from their profile.
    """
    clean_goal = goal.strip()
    if not clean_goal:
        return "Please provide a clear browser goal for the web agent."

    with _worker_lock:
        if user_id not in _user_queues:
            user_queue: queue.Queue[tuple[str, str | None]] = queue.Queue()
            _user_queues[user_id] = user_queue
            threading.Thread(
                target=_browser_worker,
                args=(user_id, user_queue),
                daemon=True,
            ).start()

    _user_queues[user_id].put((clean_goal, user_api_key))
    return f"Autonomous browser agent started for goal: '{clean_goal}'."