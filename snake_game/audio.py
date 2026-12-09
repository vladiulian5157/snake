"""Tiny optional sound effects using only the standard library."""

from __future__ import annotations

import subprocess
import sys
import threading
import tkinter as tk

WINDOWS_BEEPS = {"eat": (880, 60), "die": (220, 350), "win": (1320, 250), "record": (1320, 250)}
MAC_SOUNDS = {
    "eat": "Pop",
    "die": "Basso",
    "win": "Glass",
    "record": "Glass",
}


def _beep(freq: int, duration: int) -> None:
    try:
        import winsound

        winsound.Beep(freq, duration)
    except Exception:  # no sound device, overlapping beeps, ...
        pass


class Sound:
    """Plays short effects; silently does nothing when the platform can't."""

    def __init__(self, root: tk.Misc, enabled: bool = True) -> None:
        self.root = root
        self.enabled = enabled

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        try:
            if sys.platform.startswith("win"):
                threading.Thread(target=_beep, args=WINDOWS_BEEPS[name], daemon=True).start()
            elif sys.platform == "darwin":
                path = f"/System/Library/Sounds/{MAC_SOUNDS[name]}.aiff"
                subprocess.Popen(["afplay", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif name != "eat":  # the terminal bell is too annoying for every apple
                self.root.bell()
        except Exception:
            pass
