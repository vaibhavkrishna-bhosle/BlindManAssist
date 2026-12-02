"""TTS Service - converts alert text into spoken output without blocking the
capture/detection loop.

Design:
- A dedicated daemon worker thread owns the speech engine (COM objects must
  be used from the thread that created them).
- On Windows the native SAPI voice (SAPI.SpVoice) is used, speaking
  asynchronously so a newer, more important message can cut off the current
  one (SVSFPurgeBeforeSpeak). pyttsx3 is the fallback / non-Windows engine;
  it cannot be interrupted mid-sentence, so there `flush` only drops queued
  phrases.
- Urgent phrases (near / approaching hazards) are spoken faster and can be
  preceded by a short beep (earcon).
"""
from __future__ import annotations

import queue
import sys
import threading
import time
from dataclasses import dataclass
from typing import Optional

from .config_manager import TTSConfig
from .logger import get_logger
from .phrases import VOICE_HINTS, build_phrase  # re-exported for callers/tests

__all__ = ["TTSService", "build_phrase", "sapi_rate"]

log = get_logger("tts_service")

SVSF_ASYNC = 1
SVSF_PURGE_BEFORE_SPEAK = 2


def sapi_rate(words_per_minute: int) -> int:
    """Maps words-per-minute (pyttsx3 scale, default 175) to SAPI's -10..+10 scale."""
    return max(-10, min(10, int(round((words_per_minute - 175) / 15))))


@dataclass
class _Utterance:
    text: str
    urgent: bool = False
    interrupt: bool = False
    gen: int = 0


class TTSService:
    def __init__(self, cfg: TTSConfig):
        self.cfg = cfg
        self._queue: "queue.Queue[Optional[_Utterance]]" = queue.Queue(maxsize=10)
        self._gen = 0  # bumped by every flush; older utterances are stale
        self._gen_lock = threading.Lock()
        self._busy = threading.Event()
        self.engine_name: Optional[str] = None
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._worker_loop, name="tts-worker", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=10)

    # ---- public API -----------------------------------------------------
    def speak(self, text: str, flush: bool = False, urgent: bool = False) -> None:
        """Queues a phrase.

        flush=True drops any queued phrases and (with SAPI) stops the one being
        spoken, so this phrase is heard right away."""
        if not text:
            return
        with self._gen_lock:
            if flush:
                self._gen += 1
                self._drain()
            item = _Utterance(text=text, urgent=urgent, interrupt=flush, gen=self._gen)
        try:
            self._queue.put_nowait(item)
        except queue.Full:
            # drop the oldest phrase to make room for the newest
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(item)
            except queue.Full:
                log.warning("TTS queue full, phrase dropped: %s", text)
                return
        log.debug("Queued TTS phrase: %s (flush=%s, urgent=%s)", text, flush, urgent)

    def is_idle(self) -> bool:
        return self._queue.empty() and not self._busy.is_set()

    def wait_until_idle(self, timeout: float = 5.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.is_idle():
                return True
            time.sleep(0.05)
        return False

    def shutdown(self, timeout: float = 5.0) -> None:
        """Lets already-queued phrases finish (up to `timeout`), then stops the worker."""
        while True:
            try:
                self._queue.put(None, timeout=0.5)
                break
            except queue.Full:
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    pass
        self._thread.join(timeout=timeout)

    # ---- internals ------------------------------------------------------
    def _drain(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def _beep(self) -> None:
        if not self.cfg.earcons or sys.platform != "win32":
            return
        try:
            import winsound

            winsound.Beep(1200, 90)
        except Exception:
            pass

    def _init_sapi(self):
        try:
            import pythoncom

            pythoncom.CoInitialize()
        except Exception:
            pass
        voice = None
        try:
            import win32com.client

            voice = win32com.client.Dispatch("SAPI.SpVoice")
        except Exception:
            try:
                import comtypes.client

                voice = comtypes.client.CreateObject("SAPI.SpVoice")
            except Exception:
                return None
        try:
            voice.Rate = sapi_rate(self.cfg.rate)
            voice.Volume = max(0, min(100, int(self.cfg.volume * 100)))
            self._select_sapi_voice(voice)
        except Exception:
            log.exception("Failed to configure SAPI voice settings")
        return voice

    def _voice_wanted(self):
        hints = [self.cfg.voice] if self.cfg.voice else VOICE_HINTS.get(self.cfg.language, [])
        return [h.lower() for h in hints if h]

    def _select_sapi_voice(self, voice) -> None:
        wanted = self._voice_wanted()
        voices = voice.GetVoices()
        names = [voices.Item(i).GetDescription() for i in range(voices.Count)]
        log.info("Installed SAPI voices: %s", "; ".join(names) or "none")
        for i, name in enumerate(names):
            if any(w in name.lower() for w in wanted):
                voice.Voice = voices.Item(i)
                log.info("Using SAPI voice: %s", name)
                return
        if self.cfg.voice or self.cfg.language != "en":
            log.warning(
                "No installed voice matches %s; using the default voice. Install one under "
                "Settings > Time & language > Speech.", wanted,
            )

    def _init_pyttsx3(self):
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", self.cfg.rate)
            engine.setProperty("volume", self.cfg.volume)
            wanted = self._voice_wanted()
            for v in engine.getProperty("voices"):
                desc = f"{v.name} {' '.join(map(str, getattr(v, 'languages', []) or []))}".lower()
                if any(w in desc for w in wanted):
                    engine.setProperty("voice", v.id)
                    log.info("Using pyttsx3 voice: %s", v.name)
                    break
            return engine
        except Exception:
            log.exception("Failed to initialize pyttsx3 engine")
            return None

    def _speak_sapi(self, voice, item: _Utterance) -> None:
        base = sapi_rate(self.cfg.rate)
        boost = sapi_rate(self.cfg.rate + self.cfg.urgent_rate_boost) if item.urgent else base
        voice.Rate = boost
        voice.Speak(item.text, SVSF_ASYNC | (SVSF_PURGE_BEFORE_SPEAK if item.interrupt else 0))
        # wait for completion, but give up early if a newer phrase wants to interrupt
        while not voice.WaitUntilDone(50):
            if self._gen != item.gen:
                voice.Speak("", SVSF_ASYNC | SVSF_PURGE_BEFORE_SPEAK)
                log.debug("Interrupted: %s", item.text)
                return

    def _speak_pyttsx3(self, engine, item: _Utterance) -> None:
        engine.setProperty("rate", self.cfg.rate + (self.cfg.urgent_rate_boost if item.urgent else 0))
        engine.say(item.text)
        engine.runAndWait()

    def _worker_loop(self) -> None:
        sapi_voice = None
        py_engine = None
        try:
            if sys.platform == "win32" and self.cfg.engine in ("auto", "sapi"):
                sapi_voice = self._init_sapi()
                if sapi_voice is not None:
                    self.engine_name = "sapi"
                    log.info("Initialized native Windows SAPI voice engine")
                elif self.cfg.engine == "sapi":
                    log.warning("SAPI unavailable; falling back to pyttsx3")
            if sapi_voice is None:
                py_engine = self._init_pyttsx3()
                if py_engine is not None:
                    self.engine_name = "pyttsx3"
                    log.info("Initialized pyttsx3 voice engine")
        finally:
            self._ready.set()

        while True:
            item = self._queue.get()
            if item is None:
                break
            if item.gen != self._gen:
                continue  # superseded by a later flush
            self._busy.set()
            try:
                if item.urgent:
                    self._beep()
                if sapi_voice is not None:
                    self._speak_sapi(sapi_voice, item)
                    log.info("Spoke (SAPI): %s", item.text)
                elif py_engine is not None:
                    self._speak_pyttsx3(py_engine, item)
                    log.info("Spoke (pyttsx3): %s", item.text)
                else:
                    log.warning("No TTS engine available to speak: %s", item.text)
            except Exception:
                log.exception("TTS playback failed for phrase: '%s'", item.text)
            finally:
                self._busy.clear()

        if sys.platform == "win32":
            try:
                import pythoncom

                pythoncom.CoUninitialize()
            except Exception:
                pass
