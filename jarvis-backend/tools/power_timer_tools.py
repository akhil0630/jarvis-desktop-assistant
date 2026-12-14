import ctypes
import re
import subprocess
import threading
import winsound

_active_timers: list[threading.Timer] = []
_timer_lock = threading.Lock()


def lock_pc() -> str:
    """Locks the Windows workstation immediately."""
    try:
        ctypes.windll.user32.LockWorkStation()
        return "Locking your PC now."
    except Exception as exc:
        return f"Failed to lock PC: {exc}"


def sleep_pc() -> str:
    """Puts the Windows PC into sleep mode after a brief delay."""
    # Delay 1.5s so the HTTP response returns to the HUD before suspending
    def _do_sleep():
        try:
            ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
        except Exception as exc:
            print(f"[POWER] Failed to suspend PC: {exc}")

    timer = threading.Timer(1.5, _do_sleep)
    timer.daemon = True
    timer.start()
    return "Putting your PC to sleep."


def set_timer(seconds: int, label: str = "Timer") -> str:
    """Starts a background countdown timer that beeps and speaks when finished."""
    try:
        total_seconds = int(seconds)
    except (TypeError, ValueError):
        return "Please specify a valid number of seconds for the timer."

    if total_seconds <= 0:
        return "Please specify a positive duration for the timer."

    clean_label = re.sub(r"[^a-zA-Z0-9\s_-]", "", (label or "Timer")).strip() or "Timer"
    timer_ref: list[threading.Timer] = []

    def _on_complete():
        try:
            for _ in range(3):
                winsound.Beep(1000, 300)
        except RuntimeError:
            pass

        try:
            subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"Add-Type -AssemblyName System.Speech; "
                    f"(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{clean_label} is complete')",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            print(f"[TIMER] Speech alert failed: {exc}")
        finally:
            if timer_ref:
                with _timer_lock:
                    if timer_ref[0] in _active_timers:
                        _active_timers.remove(timer_ref[0])

    timer = threading.Timer(total_seconds, _on_complete)
    timer.daemon = True
    timer_ref.append(timer)

    with _timer_lock:
        _active_timers.append(timer)
    timer.start()

    if total_seconds >= 60 and total_seconds % 60 == 0:
        mins = total_seconds // 60
        unit = "minute" if mins == 1 else "minutes"
        return f"Timer '{clean_label}' set for {mins} {unit}."
    return f"Timer '{clean_label}' set for {total_seconds} seconds."