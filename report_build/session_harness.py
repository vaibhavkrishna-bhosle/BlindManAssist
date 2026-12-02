"""Integration harness: runs the real blind_assist.main.Session loop with the
camera replaced by a video file (paced at 10 frames/s), the voice muted
(tts.volume 0) and logs redirected to report_build/sys_test/logs.

    python session_harness.py continuous
    python session_harness.py button

Does not modify any project file.
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("YOLO_OFFLINE", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import cv2

import blind_assist.main as app
from blind_assist import controls
from blind_assist.config_manager import load_config
from blind_assist.logger import setup_logger

MODE = sys.argv[1] if len(sys.argv) > 1 else "continuous"
VIDEO = HERE / "bus_zoom.mp4"
SCRIPT = {10: controls.SCAN, 12: controls.SCAN, 30: controls.DESCRIBE, 45: controls.HELP, 70: controls.QUIT}


class VideoCamera:
    instance = None

    def __init__(self, cfg):
        self.cfg = cfg
        self.cap = None
        self.n = 0
        VideoCamera.instance = self

    def open(self):
        self.cap = cv2.VideoCapture(str(VIDEO))
        return self.cap.isOpened()

    def read_frame(self):
        time.sleep(0.1)
        ok, frame = self.cap.read()
        if not ok:
            return None
        self.n += 1
        if MODE == "button" and self.n in SCRIPT:
            app_session._pending.append(SCRIPT[self.n])
        return frame

    def reconnect(self):
        return False  # end of video = camera gone for good

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None


app.CameraManager = VideoCamera
cfg = load_config()
cfg.tts.volume = 0.0
cfg.interaction.console_keys = False
cfg.logging.log_dir = str(HERE / "sys_test" / "logs")
cfg.logging.metrics_interval_sec = 5
log_path = setup_logger(cfg.logging)
app.log.info("Harness run (%s mode) on %s. Log file: %s", MODE, VIDEO.name, log_path)
app_session = app.Session(cfg, show_preview=False, mode=MODE)
t0 = time.time()
code = 1
try:
    if app_session.start():
        code = app_session.run()
finally:
    app_session.stop()
print(f"exit={code} wall={time.time() - t0:.1f}s log={log_path}")
