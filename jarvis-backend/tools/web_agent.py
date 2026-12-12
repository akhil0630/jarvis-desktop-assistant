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

PROFILE_DIR = Path(__file__).resolve().parent.parent / "browser_profile"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
AGENT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
_task_queue: queue.Queue[str] = queue.Queue()
_worker_started = False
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
_agent_state = {
    "status": "idle",       # "idle" | "running"
    "goal": "",
    "step": 0,
    "last_action": "Standing by.",
}


def _set_state(**kwargs) -> None:
    with _state_lock:
        _agent_state.update(kwargs)


def get_web_agent_status() -> dict:
    """Returns the current live status of the autonomous browser agent."""
    with _state_lock:
        return dict(_agent_state)


def _ask_gemini_next_step(goal: str, url: str, elements: list[dict], history: list[str]) -> dict:
    if not _client:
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

    response = _client.models.generate_content(
        model=AGENT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )
    return json.loads(response.text)


def _execute_goal(context, goal: str, max_steps: int = 12) -> None:
    page = context.pages[-1] if context.pages else context.new_page()
    history: list[str] = []

    print(f"[WEB AGENT] Starting autonomous goal: {goal}")

    _set_state(status="running", goal=goal, step=0, last_action="Starting browser task...")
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
            decision = _ask_gemini_next_step(goal, page.url, elements, history)
        except Exception as e:
            print(f"[WEB AGENT] Gemini decision error: {e}")
            break

        action = decision.get("action", "done")
        reason = decision.get("reason", "")
        print(f"[WEB AGENT] Step {step}: {action} -> {reason}")
        history.append(f"{step}. {action}: {reason}")
        _set_state(status="running", goal=goal, step=0, last_action="Starting browser task...")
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
            print(f"[WEB AGENT] Step {step} action failed: {e}")
            history.append(f"Error on step {step}: {str(e)[:80]}")
        finally:
            _set_state(status="idle", last_action=f"Finished: {goal}")


def _browser_worker() -> None:
    """Persistent single-thread Playwright worker so browser & audio stay alive."""
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"],
        )
        while True:
            goal = _task_queue.get()
            try:
                _execute_goal(context, goal)
            except Exception as e:
                print(f"[WEB AGENT] Unexpected error: {e}")
            finally:
                _task_queue.task_done()
def run_web_agent(goal: str) -> str:
    """
    Launches JARVIS's autonomous browser agent to perform multi-step tasks on any website
    (e.g., playing a specific song on Spotify or YouTube, searching and adding products to cart
    on Flipkart or Amazon, or navigating web apps).

    Do NOT call this for general knowledge questions, coding help, or definitions—answer those directly.

    Args:
        goal: The complete natural-language web task for the browser agent to execute.
    """
    global _worker_started
    with _worker_lock:
        if not _worker_started:
            threading.Thread(target=_browser_worker, daemon=True).start()
            _worker_started = True

    _task_queue.put(goal.strip())
    return f"Autonomous browser agent started for goal: '{goal.strip()}'."


def run_web_agent(goal: str) -> str:
    """Queue any natural-language web task for autonomous execution."""
    global _worker_started
    with _worker_lock:
        if not _worker_started:
            threading.Thread(target=_browser_worker, daemon=True).start()
            _worker_started = True

    _task_queue.put(goal.strip())
    return f"On it. Running autonomous browser task: '{goal.strip()}'."