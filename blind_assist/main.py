"""Entry point - wires the modules together and runs the processing loop:

load config -> start speech -> load model(s) -> open camera -> loop {
  capture frame (reconnect + spoken notice if lost) -> read commands from the
  preview window and/or terminal -> detect on demand (button mode) or every
  N frames (continuous mode) -> filter, track, rank alerts -> speak ->
  draw preview
} until stopped.
"""
from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from typing import List, Optional

import cv2

from . import controls
from .alert_manager import Alert, AlertManager
from .camera_manager import CameraManager
from .config_manager import DEFAULT_CONFIG_PATH, AppConfig, ConfigError, load_config
from .detection_engine import DetectionEngine
from .logger import get_logger, setup_logger
from .phrases import build_phrase, build_scene_summary, system_phrase
from .preprocessing import is_valid_frame, prepare_for_inference
from .tts_service import TTSService
from .ui import UIOverlay, UIState

log = get_logger("main")

WINDOW_NAME = "BlindAssist"


@dataclass
class Metrics:
    inferences: int = 0
    announcements: int = 0
    errors: int = 0
    latency_total_ms: float = 0.0
    latency_max_ms: float = 0.0
    window_latencies: Optional[List[float]] = None

    def record(self, latency_ms: float) -> None:
        self.inferences += 1
        self.latency_total_ms += latency_ms
        self.latency_max_ms = max(self.latency_max_ms, latency_ms)
        if self.window_latencies is None:
            self.window_latencies = []
        self.window_latencies.append(latency_ms)

    @property
    def avg_ms(self) -> float:
        return self.latency_total_ms / self.inferences if self.inferences else 0.0

    def pop_window(self) -> List[float]:
        w, self.window_latencies = self.window_latencies or [], []
        return w


def compose_announcement(alerts: List[Alert], lang: str, speak_distance: bool) -> str:
    return ". ".join(
        build_phrase(
            a.class_name,
            a.direction,
            a.proximity,
            distance_m=a.distance_m if speak_distance else None,
            approaching=a.approaching,
            lang=lang,
        )
        for a in alerts
    )


class Session:
    def __init__(self, cfg: AppConfig, show_preview: bool, mode: str):
        self.cfg = cfg
        self.show_preview = show_preview
        self.lang = cfg.tts.language
        self.metrics = Metrics()
        self.ui = UIOverlay(center_band=cfg.alerts.center_band)
        self.state = UIState(mode=mode)
        self._pending: List[str] = []
        self._frame_size = (cfg.camera.width, cfg.camera.height)
        self._fps_ema = 0.0
        self._last_loop = time.time()
        self._last_metrics_log = time.time()

        self.tts: Optional[TTSService] = None
        self.engine: Optional[DetectionEngine] = None
        self.alerts: Optional[AlertManager] = None
        self.camera = CameraManager(cfg.camera)
        self.console = controls.ConsoleInput()

    # ---- helpers --------------------------------------------------------
    def say(self, key: str, flush: bool = True, urgent: bool = False) -> None:
        self.tts.speak(system_phrase(key, self.lang), flush=flush, urgent=urgent)

    def _ready_message(self) -> None:
        if self.state.mode == "button":
            self.state.status_message = "Ready — click Scan or press Space"
        else:
            self.state.status_message = "Continuous scanning active"

    def _show_splash(self, message: str, detail: str = "") -> None:
        if not self.show_preview:
            return
        cv2.imshow(WINDOW_NAME, self.ui.draw_splash(message, detail))
        cv2.waitKey(1)

    def _on_mouse(self, event: int, x: int, y: int, flags: int, param: object) -> None:
        action = self.ui.hit_test(x, y)
        if event == cv2.EVENT_MOUSEMOVE:
            self.state.hover_action = action
            self.state.button_hover = action == "scan"
            return
        if event != cv2.EVENT_LBUTTONDOWN or not action:
            return
        log.info("UI action '%s' via mouse click at (%d, %d)", action, x, y)
        if action == "scan":
            self._pending.append(controls.SCAN)
        elif action == "describe":
            self._pending.append(controls.DESCRIBE)
        elif action == "toggle_mode":
            self._pending.append(controls.TOGGLE_MODE)

    # ---- lifecycle ------------------------------------------------------
    def start(self) -> bool:
        if self.show_preview:
            cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
            aw, ah = self.ui.canvas_size()
            cv2.resizeWindow(WINDOW_NAME, aw, ah)
            cv2.setMouseCallback(WINDOW_NAME, self._on_mouse)
            self._show_splash("Starting BlindAssist...", "Preparing speech and camera")

        self.tts = TTSService(self.cfg.tts)
        self.say("starting")

        self._show_splash("Loading detection model...", "First launch after reboot can take a minute")
        log.info("Loading detection model (first start after a reboot can take a minute)...")
        load_start = time.time()
        try:
            self.engine = DetectionEngine(self.cfg.model)
        except Exception:
            log.exception("Failed to load detection model")
            self.say("model_failed")
            return False
        log.info("Detection model(s) loaded in %.1fs", time.time() - load_start)

        self.alerts = AlertManager(self.cfg.alerts, vertical_fov_deg=self.cfg.camera.vertical_fov_deg)
        unknown = self.alerts.unknown_class_names(self.engine.class_names)
        if unknown:
            log.warning(
                "alerts.class_map lists class names no loaded model can detect (typo, or missing "
                "model.extra_weights?): %s", ", ".join(unknown),
            )

        self._show_splash("Opening camera...", "Looking for webcam")
        if not self.camera.open():
            log.error("Could not open camera; exiting")
            self.state.camera_ok = False
            self.say("camera_failed")
            return False

        self._show_splash("Warming up model...", "Almost ready")
        self.engine.warm_up()

        if self.cfg.interaction.console_keys and self.console.start():
            log.info("Terminal keys active: Space/Enter=scan, d=describe, m=mode, h=help, q=quit")
        elif not self.show_preview:
            log.warning("No preview window and no console input: only continuous mode can work")

        self._ready_message()
        log.info("Ready in %s mode.", self.state.mode.upper())
        self.say("ready_button" if self.state.mode == "button" else "ready_continuous")
        return True

    def stop(self) -> None:
        self.console.stop()
        self.camera.release()
        if self.show_preview:
            cv2.destroyAllWindows()
        log.info(
            "Session summary: %d inferences, avg %.0f ms, max %.0f ms, %d announcements, %d errors",
            self.metrics.inferences, self.metrics.avg_ms, self.metrics.latency_max_ms,
            self.metrics.announcements, self.metrics.errors,
        )
        if self.tts is not None:
            self.say("shutting_down", flush=False)  # don't cut off a final error message
            self.tts.shutdown()
        log.info("Session ended")

    # ---- per-frame ------------------------------------------------------
    def _read_frame(self):
        frame = self.camera.read_frame()
        if is_valid_frame(frame):
            return frame
        log.warning("Invalid frame from camera")
        self.say("camera_lost")
        self.state.camera_ok = False
        self.state.status_message = "Camera lost — reconnecting..."
        if self.camera.reconnect():
            self.state.camera_ok = True
            self.say("camera_back")
            self._ready_message()
            return None
        log.error("Camera unavailable after reconnect attempts; stopping")
        self.say("camera_failed")
        raise _CameraGone()

    def _collect_commands(self) -> List[str]:
        cmds, self._pending = self._pending, []
        while True:
            c = self.console.poll()
            if c is None:
                break
            cmds.append(c)
        return cmds

    def _toggle_mode(self) -> None:
        self.state.mode = "continuous" if self.state.mode == "button" else "button"
        self.alerts.tracker.reset()
        self.state.status_message = f"Switched to {self.state.mode.title()} Mode"
        self.say("mode_continuous" if self.state.mode == "continuous" else "mode_button")
        log.info("Switched to %s mode", self.state.mode.upper())

    def _run_inference(self, frame, manual: bool, describe: bool) -> None:
        processed = prepare_for_inference(frame)
        detections = self.engine.detect(processed)
        self.metrics.record(self.engine.last_latency_ms)
        self.state.latency_ms = self.engine.last_latency_ms
        relevant = self.alerts.filter_by_class(detections)
        self.state.active_detections = relevant
        self.state.detection_timestamp = time.time()

        if describe:
            all_alerts = self.alerts.build_alerts(relevant)
            summary = build_scene_summary([(a.class_name, a.direction) for a in all_alerts], self.lang)
            self.tts.speak(summary, flush=True)
            self.state.active_alerts = all_alerts
            self.state.active_alert = all_alerts[0] if all_alerts else None
            self.state.status_message = f"Scene: {summary}"
            return

        chosen = self.alerts.select_alerts(relevant, bypass_cooldown=manual)
        urgent = any(a.urgent for a in chosen)
        # in continuous mode don't pile up non-urgent phrases behind one still playing;
        # they'll be re-evaluated on the next inference
        if chosen and not manual and not urgent and not self.tts.is_idle():
            chosen = []

        self.state.active_alerts = chosen
        self.state.active_alert = chosen[0] if chosen else None
        if chosen:
            phrase = compose_announcement(chosen, self.lang, self.cfg.tts.speak_distance)
            self.tts.speak(phrase, flush=manual or urgent, urgent=urgent)
            for a in chosen:
                self.alerts.mark_announced(a)
            self.metrics.announcements += 1
            self.state.status_message = f"Detected: {phrase}"
        elif manual:
            if self.cfg.interaction.feedback_on_empty:
                self.say("no_obstacles")
            self.state.status_message = "No obstacles detected"
        else:
            self.state.status_message = "Scanning... No new alerts"

    def _log_metrics_if_due(self) -> None:
        now = time.time()
        if now - self._last_metrics_log < self.cfg.logging.metrics_interval_sec:
            return
        self._last_metrics_log = now
        window = sorted(self.metrics.pop_window())
        if window:
            p95 = window[min(len(window) - 1, int(len(window) * 0.95))]
            log.info(
                "Metrics: %d inferences in last window, median %.0f ms, p95 %.0f ms, loop %.1f fps",
                len(window), window[len(window) // 2], p95, self._fps_ema,
            )

    def run(self) -> int:
        frame_count = 0
        exit_code = 0
        try:
            while True:
                try:
                    frame = self._read_frame()
                except _CameraGone:
                    exit_code = 1
                    break
                if frame is None:
                    continue
                frame_count += 1
                self._frame_size = (frame.shape[1], frame.shape[0])

                now = time.time()
                dt = now - self._last_loop
                self._last_loop = now
                if dt > 0:
                    self._fps_ema = 1 / dt if self._fps_ema == 0 else 0.9 * self._fps_ema + 0.1 / dt
                self.state.fps = self._fps_ema

                scan = describe = False
                for cmd in self._collect_commands():
                    if cmd == controls.QUIT:
                        log.info("Quit requested by user")
                        return exit_code
                    if cmd == controls.TOGGLE_MODE:
                        self._toggle_mode()
                    elif cmd == controls.HELP:
                        self.say("help")
                    elif cmd == controls.SCAN:
                        scan = True
                    elif cmd == controls.DESCRIBE:
                        describe = True
                if scan or describe:
                    self.state.is_trigger_active = True
                    self.state.trigger_timestamp = now

                auto = self.state.mode == "continuous" and frame_count % self.cfg.model.infer_every_n_frames == 0
                if scan or describe or auto:
                    try:
                        self._run_inference(frame, manual=scan or describe, describe=describe)
                    except Exception:
                        self.metrics.errors += 1
                        log.exception("Error processing frame %d (continuing)", frame_count)
                        if scan or describe:
                            self.say("error")

                self._log_metrics_if_due()

                if self.show_preview:
                    self.state.camera_ok = True
                    cv2.imshow(WINDOW_NAME, self.ui.draw(frame, self.state))
                    cmd = controls.command_for_cv_key(cv2.waitKeyEx(1))
                    if cmd:
                        self._pending.append(cmd)
                    try:
                        if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                            log.info("App window closed by user")
                            return exit_code
                    except cv2.error:
                        log.info("App window closed by user")
                        return exit_code
        except KeyboardInterrupt:
            log.info("Interrupted by user")
        return exit_code


class _CameraGone(Exception):
    pass


def run(
    config_path: str = str(DEFAULT_CONFIG_PATH),
    show_preview: bool = True,
    mode_override: Optional[str] = None,
    language_override: Optional[str] = None,
) -> int:
    try:
        cfg = load_config(config_path)
    except ConfigError as exc:
        print(f"Failed to load config '{config_path}': {exc}", file=sys.stderr)
        return 1
    if language_override:
        cfg.tts.language = language_override

    log_path = setup_logger(cfg.logging)
    log.info("Session started. Log file: %s", log_path)

    session = Session(cfg, show_preview=show_preview, mode=mode_override or cfg.interaction.mode)
    try:
        if not session.start():
            return 1
        return session.run()
    finally:
        session.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart Blind Assistance System")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), help="Path to config YAML")
    parser.add_argument("--no-preview", action="store_true", help="Run without the preview window (use terminal keys)")
    parser.add_argument(
        "--mode",
        choices=["button", "continuous"],
        default=None,
        help="Trigger mode: 'button' (on-demand recognize and speak) or 'continuous' (auto-scan)",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run in continuous scanning mode (shortcut for --mode continuous)",
    )
    parser.add_argument("--language", choices=["en", "hi", "pa"], help="Override tts.language")
    args = parser.parse_args()

    mode_override = "continuous" if args.continuous else args.mode
    sys.exit(
        run(
            args.config,
            show_preview=not args.no_preview,
            mode_override=mode_override,
            language_override=args.language,
        )
    )


if __name__ == "__main__":
    main()
