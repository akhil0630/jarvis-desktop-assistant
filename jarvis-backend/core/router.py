import re
import webbrowser

from core.memory import get_all_notes, remove_note, save_note
from tools.system_tools import get_current_time, get_system_status, open_app
from tools.web_tools import play_on_youtube, search_google, search_spotify
from tools.briefing_tools import get_news, get_daily_briefing
from tools.weather_tools import get_weather
from tools.media_tools import (
    media_play_pause,
    media_next_track,
    media_previous_track,
    volume_up,
    volume_down,
    volume_mute,
)
from tools.desktop_tools import (
    take_screenshot,
    screenshot_website,
    read_clipboard,
    copy_to_clipboard,
)
from tools.power_timer_tools import lock_pc, sleep_pc, set_timer
from tools.automation_tools import (
    move_mouse,
    click_mouse,
    drag_mouse,
    scroll_screen,
    type_text,
    press_hotkey,
    open_desktop_app,
    close_desktop_app,
    restart_desktop_app,
    window_action,
    activate_coding_mode,
    deactivate_coding_mode,
)
from tools.file_tools import find_file, open_folder, open_file, launch_workspace
from tools.routine_tools import run_routine, list_routines
from tools.web_agent import run_web_agent

KNOWN_APPS = {"notepad", "calculator", "chrome", "vscode", "cmd", "explorer"}


def _clean_text(text: str) -> str:
    """Lowercase, strip punctuation, and remove leading 'jarvis' wake word."""
    cleaned = text.lower().strip()
    cleaned = re.sub(r"^(hey\s+|ok\s+)?jarvis[\s,:-]*", "", cleaned)
    cleaned = cleaned.rstrip("?.!")
    return cleaned.strip()


def route_local_command(text: str, user_id: int = 1) -> dict | None:
    """
    Matches simple, predictable commands locally without calling Gemini.
    Returns {reply, action} if handled, or None to fall back to Gemini.
    """
    cmd = _clean_text(text)

    # 1. Current Time
    if re.search(r"\b(what time|current time|time is it|tell me the time)\b", cmd) or cmd == "time":
        now = get_current_time()
        print(f"[LOCAL] get_current_time -> {now}")
        return {"reply": f"It is {now}.", "action": "local:get_current_time"}

    # 2. System Status (CPU, RAM, Battery)
    if re.search(r"\b(system status|battery|cpu|ram usage|pc status)\b", cmd):
        status = get_system_status()
        print(f"[LOCAL] get_system_status -> {status}")
        return {"reply": f"System status: {status}.", "action": "local:get_system_status"}

    # 3. Open Local Windows App
    app_match = re.match(r"^(?:open|launch|start)\s+([a-z0-9\s]+)$", cmd)
    if app_match:
        target = app_match.group(1).strip().replace(" ", "")
        aliases = {"vs": "vscode", "code": "vscode", "calc": "calculator", "commandprompt": "cmd"}
        app_name = aliases.get(target, target)
        if app_name in KNOWN_APPS:
            result = open_app(app_name)
            print(f"[LOCAL] open_app({app_name}) -> {result}")
            return {"reply": f"Opening {app_name}.", "action": "local:open_app"}

    # 4. Media & Volume Controls (Zero Quota)
    if re.fullmatch(r"(pause|resume|play pause|pause music|resume music|pause video|stop music)", cmd):
        media_play_pause()
        print("[LOCAL] media_play_pause")
        return {"reply": "Done.", "action": "local:media_play_pause"}

    if re.search(r"\b(next song|next track|skip song|skip track|next video)\b", cmd):
        media_next_track()
        print("[LOCAL] media_next_track")
        return {"reply": "Skipping to the next track.", "action": "local:media_next_track"}

    if re.search(r"\b(previous song|previous track|last song|go back track)\b", cmd):
        media_previous_track()
        print("[LOCAL] media_previous_track")
        return {"reply": "Going back to the previous track.", "action": "local:media_previous_track"}

    if re.search(
        r"\b(volume up|sound up|audio up|louder|(?:increase|raise|turn up|boost)\s+(?:the\s+)?(?:volume|sound|audio))\b",
        cmd,
    ):
        pct_match = re.search(r"(\d+)\s*%?", cmd)
        steps = max(1, int(pct_match.group(1)) // 2) if pct_match else 5
        volume_up(steps)
        print(f"[LOCAL] volume_up({steps})")
        return {"reply": f"Volume turned up by {steps * 2}%.", "action": "local:volume_up"}

    if re.search(
        r"\b(volume down|sound down|audio down|quieter|(?:decrease|lower|reduce|turn down)\s+(?:the\s+)?(?:volume|sound|audio))\b",
        cmd,
    ):
        pct_match = re.search(r"(\d+)\s*%?", cmd)
        steps = max(1, int(pct_match.group(1)) // 2) if pct_match else 5
        volume_down(steps)
        print(f"[LOCAL] volume_down({steps})")
        return {"reply": f"Volume turned down by {steps * 2}%.", "action": "local:volume_down"}

    if re.search(r"\b(mute|unmute|mute volume|mute audio)\b", cmd):
        volume_mute()
        print("[LOCAL] volume_mute")
        return {"reply": "Toggled mute.", "action": "local:volume_mute"}

    # 4.5. Notes & Reminders (Zero Quota, Scoped Per User)
    note_add_match = re.match(
        r"^(?:take a note|add note|save note|note that|remember that|remind me to)\s*:?\s*(.+)$",
        cmd,
    )
    if note_add_match:
        content = note_add_match.group(1).strip()
        if content:
            note_id = save_note(content, user_id=user_id)
            reply = f"Saved note #{note_id}: {content}"
            print(f"[LOCAL] add_note(user={user_id}) -> {reply}")
            return {"reply": reply, "action": "local:add_note"}

    if re.search(r"\b(show my notes|list notes|read my notes|what are my notes|my notes)\b", cmd):
        notes = get_all_notes(user_id=user_id)
        reply = (
            "\n".join(f"#{n['id']}: {n['content']}" for n in notes)
            if notes
            else "You have no saved notes."
        )
        print(f"[LOCAL] list_notes(user={user_id})")
        return {"reply": reply, "action": "local:list_notes"}

    note_del_match = re.search(r"\b(?:delete|remove)\s+note\s+#?(\d+)\b", cmd)
    if note_del_match:
        note_id = int(note_del_match.group(1))
        deleted = remove_note(note_id, user_id=user_id)
        reply = f"Deleted note #{note_id}." if deleted else f"Note #{note_id} not found."
        print(f"[LOCAL] delete_note({note_id}, user={user_id}) -> {reply}")
        return {"reply": reply, "action": "local:delete_note"}

    # 4.8. Weather, News & Daily Briefing (Zero Quota)
    if re.search(r"\b(daily briefing|morning briefing|give me my briefing|brief me)\b", cmd):
        city_match = re.search(r"\b(?:in|for)\s+([a-z\s]+)$", cmd)
        city = city_match.group(1).strip() if city_match else ""
        reply = get_daily_briefing(city)
        print(f"[LOCAL] get_daily_briefing({city})")
        return {"reply": reply, "action": "local:get_daily_briefing"}

    if re.search(r"\b(weather|temperature|forecast)\b", cmd, re.IGNORECASE):
        text_lower = cmd.lower().strip(" ?.!,'\"")
        city = ""

        after_match = re.search(
            r"\b(?:weather|temperature|forecast)(?:\s+report|\s+update)?\s+(?:in|for|at|of)\s+([a-zA-Z\s,.-]+?)(?:\s+(?:today|tomorrow|now|right now|please))?$",
            text_lower,
        )
        before_match = re.search(
            r"^([a-zA-Z\s,.-]+?)\s+(?:weather|temperature|forecast)\b",
            text_lower,
        )

        if after_match:
            city = after_match.group(1).strip(" ?.!,'\"")
        elif before_match:
            candidate = before_match.group(1).strip(" ?.!,'\"")
            if candidate not in {
                "what is",
                "whats",
                "what is the",
                "check",
                "get",
                "show",
                "tell me",
                "today",
                "todays",
            }:
                city = candidate

        reply = get_weather(city)
        print(f"[LOCAL] get_weather({city!r})")
        return {"reply": reply, "action": "local:get_weather"}

    if re.search(r"\b(news|headlines)\b", cmd):
        topic_match = re.search(
            r"\b(?:about|on|for)\s+([a-z0-9\s]+)$|\b(tech|technology|sports|cricket|business|science|world|entertainment)\s+(?:news|headlines)\b",
            cmd,
        )
        topic = ""
        if topic_match:
            topic = (topic_match.group(1) or topic_match.group(2) or "").strip()
        reply = get_news(topic=topic, count=5)
        print(f"[LOCAL] get_news({topic})")
        return {"reply": reply, "action": "local:get_news"}

    # 4.85. Open Website + Take Screenshot (Zero Quota)
    site_ss_match = re.search(
        r"(?:open\s+([a-z0-9.-]+)\s+(?:and\s+)?(?:take\s+a\s+)?screenshot"
        r"|(?:take\s+a\s+)?screenshot\s+of\s+([a-z0-9.-]+))",
        cmd,
    )
    if site_ss_match:
        site = (site_ss_match.group(1) or site_ss_match.group(2) or "").strip()
        if site and site not in ("it", "this", "screen", "my"):
            reply = screenshot_website(site, wait_seconds=4)
            print(f"[LOCAL] screenshot_website({site}) -> {reply}")
            return {"reply": reply, "action": "local:screenshot_website"}

    # 4.9. Screenshot & Clipboard Tools (Zero Quota)
    if re.search(r"\b(take a screenshot|capture screen|screenshot|screen capture)\b", cmd):
        label_match = re.search(r"\b(?:named|called|as)\s+([a-z0-9_-]+)\b", cmd)
        label = label_match.group(1) if label_match else ""
        reply = take_screenshot(label)
        print(f"[LOCAL] take_screenshot({label}) -> {reply}")
        return {"reply": reply, "action": "local:take_screenshot"}

    if re.search(r"\b(read clipboard|what is on my clipboard|whats on my clipboard|show clipboard|paste clipboard)\b", cmd):
        reply = read_clipboard()
        print("[LOCAL] read_clipboard")
        return {"reply": reply, "action": "local:read_clipboard"}

    copy_match = re.match(r"^(?:copy|copy to clipboard)\s*:?\s*(.+)$", cmd)
    if copy_match:
        content = copy_match.group(1).strip()
        if content:
            reply = copy_to_clipboard(content)
            print(f"[LOCAL] copy_to_clipboard -> {content}")
            return {"reply": reply, "action": "local:copy_to_clipboard"}

    # 4.95. Power & Timers (Zero Quota)
    if re.search(r"\b(lock pc|lock screen|lock my pc|lock computer)\b", cmd):
        return {"reply": lock_pc(), "action": "local:lock_pc"}

    if re.search(r"\b(sleep pc|put pc to sleep|sleep computer|go to sleep)\b", cmd):
        return {"reply": sleep_pc(), "action": "local:sleep_pc"}

    timer_match = re.search(
        r"\b(?:set a |start a )?timer\s+(?:for\s+)?(\d+)\s*(seconds?|secs?|minutes?|mins?)\b",
        cmd,
    )
    if timer_match:
        value = int(timer_match.group(1))
        unit = timer_match.group(2)
        total_seconds = value * 60 if unit.startswith("min") else value
        return {"reply": set_timer(total_seconds), "action": "local:set_timer"}

    # 4.96. Mouse & Keyboard Automation (Zero Quota)
    move_xy = re.search(r"\bmove mouse to\s+(\d+)[,\s]+(\d+)\b", cmd)
    if move_xy:
        return {
            "reply": move_mouse(int(move_xy.group(1)), int(move_xy.group(2))),
            "action": "local:move_mouse",
        }

    move_dir = re.search(r"\bmove mouse\s+(up|down|left|right)(?:\s+(\d+))?\b", cmd)
    if move_dir:
        dist = int(move_dir.group(2)) if move_dir.group(2) else 150
        offsets = {"up": (0, -dist), "down": (0, dist), "left": (-dist, 0), "right": (dist, 0)}
        dx, dy = offsets[move_dir.group(1)]
        return {"reply": move_mouse(dx, dy, relative=True), "action": "local:move_mouse"}

    if re.search(r"\bdouble click\b", cmd):
        return {"reply": click_mouse("double"), "action": "local:double_click"}

    if re.search(r"\bright click\b", cmd):
        return {"reply": click_mouse("right"), "action": "local:right_click"}

    if re.fullmatch(r"(?:left )?click", cmd):
        return {"reply": click_mouse("left"), "action": "local:click"}

    drag_dir = re.search(r"\bdrag\s+(up|down|left|right)(?:\s+(\d+))?\b", cmd)
    if drag_dir:
        dist = int(drag_dir.group(2)) if drag_dir.group(2) else 200
        offsets = {"up": (0, -dist), "down": (0, dist), "left": (-dist, 0), "right": (dist, 0)}
        dx, dy = offsets[drag_dir.group(1)]
        return {"reply": drag_mouse(dx, dy), "action": "local:drag_mouse"}

    scroll_match = re.search(r"\bscroll\s+(up|down)(?:\s+(\d+))?\b", cmd)
    if scroll_match:
        amt = int(scroll_match.group(2)) if scroll_match.group(2) else 500
        return {"reply": scroll_screen(scroll_match.group(1), amt), "action": "local:scroll"}

    type_match = re.match(r"^type\s+(.+)$", cmd)
    if type_match:
        return {"reply": type_text(type_match.group(1)), "action": "local:type_text"}

    if re.search(r"\b(ctrl\s*\+\s*c|control c|press copy)\b", cmd):
        return {"reply": press_hotkey(["ctrl", "c"]), "action": "local:hotkey"}
    if re.search(r"\b(ctrl\s*\+\s*shift\s*\+\s*esc|task manager)\b", cmd):
        return {"reply": press_hotkey(["ctrl", "shift", "esc"]), "action": "local:hotkey"}
    if re.search(r"\b(win\s*\+\s*d|show desktop)\b", cmd):
        return {"reply": press_hotkey(["win", "d"]), "action": "local:hotkey"}

    hotkey_match = re.match(r"^(?:press|hotkey)\s+([a-z0-9+\s]+)$", cmd)
    if hotkey_match and ("+" in hotkey_match.group(1) or " " in hotkey_match.group(1).strip()):
        raw_keys = re.split(r"[\s+]+", hotkey_match.group(1).strip())
        return {"reply": press_hotkey(raw_keys), "action": "local:hotkey"}

    # 4.97. App & Window Controls (Zero Quota)
    restart_match = re.match(r"^restart\s+(chrome|vs code|vscode|code|notepad)$", cmd)
    if restart_match:
        return {"reply": restart_desktop_app(restart_match.group(1)), "action": "local:restart_app"}

    close_match = re.match(r"^close\s+(chrome|vs code|vscode|code|notepad)$", cmd)
    if close_match:
        return {"reply": close_desktop_app(close_match.group(1)), "action": "local:close_app"}

    open_app_match = re.match(r"^open\s+(chrome|vs code|vscode|code)$", cmd)
    if open_app_match:
        return {"reply": open_desktop_app(open_app_match.group(1)), "action": "local:open_app"}

    if re.search(r"\b(switch window|next window|alt tab)\b", cmd):
        return {"reply": window_action("switch"), "action": "local:switch_window"}

    if re.search(r"\b(minimize|minimize window)\b", cmd):
        return {"reply": window_action("minimize"), "action": "local:minimize_window"}

    if re.search(r"\b(maximize|maximize window)\b", cmd):
        return {"reply": window_action("maximize"), "action": "local:maximize_window"}

    # 4.98. Local File/Folder Search & Workspaces (Zero Quota)
    ws_match = re.search(r"\b(?:launch|open|start)\s+([a-z0-9_-]+)\s+workspace\b", cmd)
    if ws_match:
        ws_name = ws_match.group(1).strip()
        return {"reply": launch_workspace(ws_name), "action": "local:launch_workspace"}

    # Requires "file" or "folder" so general "search ..." queries go to Gemini on-screen
    find_match = re.match(r"^(?:find|search|locate)\s+(?:file|folder)\s+(.+)$", cmd)
    if find_match:
        target = find_match.group(1).strip()
        if target:
            return {"reply": find_file(target), "action": "local:find_file"}

    folder_match = re.match(r"^open\s+(?:my\s+)?([a-z0-9_\s-]+?)\s+folder$", cmd)
    if folder_match:
        return {"reply": open_folder(folder_match.group(1).strip()), "action": "local:open_folder"}

    file_match = re.match(r"^open\s+file\s+(.+)$", cmd)
    if file_match:
        return {"reply": open_file(file_match.group(1).strip()), "action": "local:open_file"}

    # 4.99. Multi-Step Voice Routines & Macros (Zero Quota)
    if re.search(r"\b(list routines|show routines|what routines|my routines)\b", cmd):
        return {"reply": list_routines(), "action": "local:list_routines"}

    # Check DEACTIVATE first so it never triggers activate
    if re.search(
        r"\b(deactivate|disable|exit|stop|end|close|turn off)\s+(?:the\s+)?cod(?:e|ing)\s*mode\b",
        cmd,
        re.IGNORECASE,
    ):
        reply = deactivate_coding_mode()
        print("[LOCAL] deactivate_coding_mode()")
        return {"reply": reply, "action": "local:deactivate_coding_mode"}

    # Check ACTIVATE second
    if re.search(
        r"\b(?:activate|start|enable|open|launch|turn on)?\s*(?:the\s+)?cod(?:e|ing)\s*mode\b",
        cmd,
        re.IGNORECASE,
    ):
        reply = activate_coding_mode()
        print("[LOCAL] activate_coding_mode()")
        return {"reply": reply, "action": "local:activate_coding_mode"}

    routine_match = re.search(
        r"\b(?:activate|start|run|enable)?\s*(study|coding|focus|morning)\s*(?:mode|routine)\b",
        cmd,
    )
    if routine_match:
        name = routine_match.group(1)
        return {"reply": run_routine(name), "action": f"local:routine_{name}"}

    # 4.995. Autonomous Multi-Step Web Agent (Any Website, Scoped Per User)
    if re.search(
        r"\b(open|go to|visit)\s+[a-z0-9.-]+\s+and\s+(search|find|play|click|add|order|check|open|watch)\b",
        cmd,
        re.IGNORECASE,
    ) or re.search(r"\b(add\s+to\s+cart|play\s+.+\s+on\s+spotify)\b", cmd, re.IGNORECASE):
        reply = run_web_agent(text, user_id=user_id)
        print(f"[WEB AGENT] Queued (user={user_id}) -> {text}")
        return {"reply": reply, "action": "agent:web_browser"}

    # 5. Play on YouTube
    yt_match = re.match(r"^play\s+(.+?)(?:\s+on\s+youtube)?$", cmd)
    if yt_match and "spotify" not in cmd:
        song = yt_match.group(1).strip()
        if song:
            result = play_on_youtube(song)
            print(f"[LOCAL] play_on_youtube({song}) -> {result}")
            return {"reply": f"Playing {song} on YouTube.", "action": "local:play_on_youtube"}

    # 6. Search on Spotify
    sp_match = re.match(r"^(?:play|search)\s+(.+?)\s+on\s+spotify$", cmd)
    if sp_match:
        song = sp_match.group(1).strip()
        if song:
            result = search_spotify(song)
            print(f"[LOCAL] search_spotify({song}) -> {result}")
            return {"reply": f"Searching {song} on Spotify.", "action": "local:search_spotify"}

    # 7. Open Google ONLY when explicitly requested; all other questions go to Gemini on-screen
    if re.search(r"\bopen\s+google(\s+website)?\b", cmd, re.IGNORECASE):
        webbrowser.open("https://www.google.com")
        print("[LOCAL] open_google")
        return {"reply": "Opening Google in your browser.", "action": "local:open_google"}

    google_match = re.match(r"^search\s+google\s+for\s+(.+)$", cmd)
    if google_match:
        query = google_match.group(1).strip()
        if query:
            result = search_google(query)
            print(f"[LOCAL] search_google({query}) -> {result}")
            return {"reply": f"Searching Google for {query}.", "action": "local:search_google"}

    # No local match -> let Gemini handle it and display the answer on-screen
    return None