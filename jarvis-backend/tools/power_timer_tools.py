import ctypes
import subprocess
import threading
import winsound

_active_timers: list[threading.Timer] = []


def lock_pc() -> str:
    """Locks the Windows workstation immediately."""
    ctypes.windll.user32.LockWorkStation()
    return "Locking your PC now."


def sleep_pc() -> str:
    """Puts the Windows PC into sleep mode."""
    # Delay 1.5s so the HTTP response returns to the HUD before suspending
    def _do_sleep():
        ctypes.windll.powrprof.SetSuspendState(0, 1, 0)

    threading.Timer(1.5, _do_sleep).start()
    return "Putting your PC to sleep."


def set_timer(seconds: int, label: str = "Timer") -> str:
    """Starts a background countdown timer that beeps and speaks when finished."""
    if seconds <= 0:
        return "Please specify a positive duration for the timer."

    def _on_complete():
        for _ in range(3):
            winsound.Beep(1000, 300)
        safe_label = label.replace("'", "")
        subprocess.Popen(
            [
                "powershell",
                "-Command",
                f"Add-Type -AssemblyName System.Speech; "
                f"(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{safe_label} is complete')",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    timer = threading.Timer(seconds, _on_complete)
    timer.daemon = True
    timer.start()
    _active_timers.append(timer)

    if seconds >= 60 and seconds % 60 == 0:
        mins = seconds // 60
        unit = "minute" if mins == 1 else "minutes"
        return f"Timer '{label}' set for {mins} {unit}."
    return f"Timer '{label}' set for {seconds} seconds."