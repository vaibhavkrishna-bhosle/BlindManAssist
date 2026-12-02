"""User input -> commands.

Two sources feed the same command set:
- the preview window (cv2.waitKeyEx key codes, mouse clicks on the button)
- the terminal (ConsoleInput thread) - the only input when running with
  --no-preview, and it lets a USB presentation clicker or foot pedal that
  sends PageDown / arrow keys act as a physical scan button.
"""
from __future__ import annotations

import queue
import sys
import threading
from typing import Optional

from .logger import get_logger

log = get_logger("controls")

SCAN, DESCRIBE, TOGGLE_MODE, HELP, QUIT = "scan", "describe", "toggle_mode", "help", "quit"

_CHAR_COMMANDS = {
    " ": SCAN, "\r": SCAN, "\n": SCAN, "c": SCAN, "r": SCAN,
    "d": DESCRIBE,
    "m": TOGGLE_MODE, "b": TOGGLE_MODE,
    "h": HELP, "?": HELP,
    "q": QUIT, "\x1b": QUIT,
}

# cv2.waitKeyEx codes for special keys on Windows (PageUp/PageDown/arrows)
_WIN_EXT_KEYS = {
    0x220000: SCAN,      # PageDown (presentation clicker "next")
    0x270000: SCAN,      # Right arrow
    0x210000: DESCRIBE,  # PageUp (presentation clicker "previous")
    0x250000: DESCRIBE,  # Left arrow
}
# msvcrt.getwch() second byte after a '\xe0' / '\x00' prefix
_MSVCRT_EXT_KEYS = {"Q": SCAN, "M": SCAN, "I": DESCRIBE, "K": DESCRIBE}


def command_for_char(ch: str) -> Optional[str]:
    return _CHAR_COMMANDS.get(ch.lower()) if ch else None


def command_for_cv_key(key: int) -> Optional[str]:
    """Maps a cv2.waitKeyEx() result to a command (-1 = no key)."""
    if key is None or key < 0:
        return None
    if key in _WIN_EXT_KEYS:
        return _WIN_EXT_KEYS[key]
    low = key & 0xFF
    if key > 0xFF and low == 0:
        return None
    return command_for_char(chr(low))


class ConsoleInput:
    """Reads single key presses from the terminal on a background thread."""

    def __init__(self) -> None:
        self.commands: "queue.Queue[str]" = queue.Queue()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> bool:
        if sys.platform == "win32":
            target = self._run_msvcrt
        elif sys.stdin is not None and sys.stdin.isatty():
            target = self._run_lines
        else:
            log.info("No interactive terminal; console keys disabled")
            return False
        self._thread = threading.Thread(target=target, name="console-input", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()

    def poll(self) -> Optional[str]:
        try:
            return self.commands.get_nowait()
        except queue.Empty:
            return None

    def _emit(self, cmd: Optional[str]) -> None:
        if cmd:
            log.info("Console command: %s", cmd)
            self.commands.put(cmd)

    def _run_msvcrt(self) -> None:
        import msvcrt
        import time

        while not self._stop.is_set():
            if not msvcrt.kbhit():
                time.sleep(0.02)
                continue
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                self._emit(_MSVCRT_EXT_KEYS.get(msvcrt.getwch()))
            elif ch == "\x03":
                self._emit(QUIT)
            else:
                self._emit(command_for_char(ch))

    def _run_lines(self) -> None:
        # POSIX fallback: line-buffered; an empty line (Enter) scans
        for line in sys.stdin:
            if self._stop.is_set():
                break
            text = line.strip()
            self._emit(SCAN if not text else command_for_char(text[0]))
