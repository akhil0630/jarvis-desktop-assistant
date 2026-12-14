import pyautogui


def _safe_press(key: str, presses: int = 1, interval: float = 0.05) -> str | None:
    """Safely triggers a Windows media key press, returning an error string on failure."""
    try:
        pyautogui.press(key, presses=presses, interval=interval)
        return None
    except Exception as exc:
        return f"Media control failed ({key}): {exc}"


def media_play_pause() -> str:
    """Toggles play/pause for the active media player on Windows."""
    err = _safe_press("playpause")
    return err or "Toggled play/pause."


def media_next_track() -> str:
    """Skips to the next song or video track."""
    err = _safe_press("nexttrack")
    return err or "Skipped to next track."


def media_previous_track() -> str:
    """Goes back to the previous song or video track."""
    err = _safe_press("prevtrack")
    return err or "Went to previous track."


def volume_up(steps: int = 5) -> str:
    """Increases Windows system volume.

    Args:
        steps: Number of volume-up key presses (default 5, ~10% increase).
    """
    safe_steps = max(1, min(int(steps), 25))
    err = _safe_press("volumeup", presses=safe_steps)
    return err or f"Increased volume by {safe_steps * 2}%."


def volume_down(steps: int = 5) -> str:
    """Decreases Windows system volume.

    Args:
        steps: Number of volume-down key presses (default 5, ~10% decrease).
    """
    safe_steps = max(1, min(int(steps), 25))
    err = _safe_press("volumedown", presses=safe_steps)
    return err or f"Decreased volume by {safe_steps * 2}%."


def volume_mute() -> str:
    """Toggles Windows system audio mute on or off."""
    err = _safe_press("volumemute")
    return err or "Toggled mute."