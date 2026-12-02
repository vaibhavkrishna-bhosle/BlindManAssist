import time

from blind_assist.config_manager import TTSConfig
from blind_assist.tts_service import TTSService, sapi_rate


class FakeEngine:
    """Stands in for pyttsx3 so the queue logic can be tested without audio."""

    def __init__(self):
        self.spoken = []
        self.props = {}

    def setProperty(self, k, v):
        self.props[k] = v

    def say(self, text):
        self.spoken.append((text, self.props.get("rate")))

    def runAndWait(self):
        time.sleep(0.05)


def make_service(monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(TTSService, "_init_pyttsx3", lambda self: engine)
    svc = TTSService(TTSConfig(engine="pyttsx3", rate=175, urgent_rate_boost=30, earcons=False))
    return svc, engine


def test_sapi_rate_mapping():
    assert sapi_rate(175) == 0
    assert sapi_rate(205) == 2
    assert sapi_rate(1000) == 10
    assert sapi_rate(0) == -10


def test_speaks_in_order_and_urgent_is_faster(monkeypatch):
    svc, engine = make_service(monkeypatch)
    svc.speak("one")
    svc.speak("two", urgent=True)
    assert svc.wait_until_idle(timeout=3)
    svc.shutdown()
    assert engine.spoken == [("one", 175), ("two", 205)]


def test_flush_drops_stale_phrases(monkeypatch):
    svc, engine = make_service(monkeypatch)
    for i in range(5):
        svc.speak(f"old {i}")
    svc.speak("latest", flush=True)
    assert svc.wait_until_idle(timeout=3)
    svc.shutdown()
    assert engine.spoken[-1][0] == "latest"
    assert len(engine.spoken) <= 2  # at most the one already playing + latest


def test_shutdown_finishes_queued_phrase(monkeypatch):
    svc, engine = make_service(monkeypatch)
    svc.speak("final message")
    svc.shutdown()
    assert engine.spoken and engine.spoken[-1][0] == "final message"
