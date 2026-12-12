from .system_tools import get_current_time, get_system_status, open_app
from .web_tools import open_website, search_google, play_on_youtube, search_spotify
from .media_tools import (
    media_play_pause,
    media_next_track,
    media_previous_track,
    volume_up,
    volume_down,
    volume_mute,
)
from .notes_tools import add_note, list_notes, delete_note
from .briefing_tools import get_weather, get_news, get_daily_briefing
from .desktop_tools import take_screenshot, read_clipboard, copy_to_clipboard
from .desktop_tools import (
    take_screenshot,
    screenshot_website,
    read_clipboard,
    copy_to_clipboard,
)
from .power_timer_tools import lock_pc, sleep_pc, set_timer
from .automation_tools import (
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
)
from .file_tools import find_file, open_folder, open_file, launch_workspace
from .routine_tools import run_routine, list_routines
from .weather_tools import get_weather

ALL_TOOLS = [
    get_current_time,
    get_system_status,
    open_app,
    open_website,
    search_google,
    play_on_youtube,
    search_spotify,
    media_play_pause,
    media_next_track,
    media_previous_track,
    volume_up,
    volume_down,
    volume_mute,
    add_note,
    list_notes,
    delete_note,
    get_weather,
    get_news,
    get_daily_briefing,
    take_screenshot,
    read_clipboard,
    copy_to_clipboard,
    screenshot_website,
    lock_pc,
    sleep_pc,
    set_timer,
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
    find_file,
    open_folder,
    open_file,
    launch_workspace,
    run_routine,
    list_routines,
]