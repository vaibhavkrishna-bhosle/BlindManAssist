"""Appendix A validation step: test the text-to-speech engine independently
before integrating it into the full pipeline.

    python scripts/validate_tts.py              # language from config
    python scripts/validate_tts.py --language hi
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blind_assist.config_manager import load_config
from blind_assist.logger import setup_logger
from blind_assist.phrases import build_phrase, system_phrase
from blind_assist.tts_service import TTSService


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", choices=["en", "hi", "pa"])
    args = parser.parse_args()

    cfg = load_config()
    if args.language:
        cfg.tts.language = args.language
    cfg.logging.console = True
    setup_logger(cfg.logging)
    lang = cfg.tts.language

    print("Initializing TTS engine...")
    tts = TTSService(cfg.tts)
    print(f"Engine: {tts.engine_name or 'NONE'}  language: {lang}")
    if tts.engine_name is None:
        print("FAILED: no speech engine could be initialised.")
        return 1

    tests = [
        ("normal", build_phrase("person", "center", "medium", distance_m=2.0, lang=lang), False),
        ("urgent (faster + beep)", build_phrase("vehicle", "right", "near", approaching=True, lang=lang), True),
        ("system", system_phrase("no_obstacles", lang), False),
    ]
    for i, (label, phrase, urgent) in enumerate(tests, 1):
        print(f"[{i}/{len(tests)}] {label}: '{phrase}'")
        tts.speak(phrase, flush=True, urgent=urgent)
        tts.wait_until_idle(timeout=10)

    print("[interrupt] starting a long phrase, then interrupting it after 1 s...")
    tts.speak(system_phrase("help", lang), flush=True)
    time.sleep(1.0)
    tts.speak(build_phrase("bicycle", "left", "near", lang=lang), flush=True, urgent=True)
    tts.wait_until_idle(timeout=10)

    tts.shutdown()
    print("OK: if you heard every phrase (and the long one was cut off), TTS is working properly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
