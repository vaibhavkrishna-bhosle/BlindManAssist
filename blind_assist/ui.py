"""Modern app-style preview window.

Composes the live camera feed into a fixed desktop-app canvas with a header,
sidebar controls, metrics, and status bar — so the product feels like software
rather than a raw OpenCV debug window.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from .alert_manager import Alert
from .detection_engine import Detection

# App chrome (BGR)
_BG = (28, 26, 22)           # deep slate
_PANEL = (42, 38, 34)        # raised panel
_PANEL_ALT = (52, 48, 44)    # inset card
_BORDER = (70, 64, 58)       # subtle edge
_TEXT = (245, 242, 238)      # near-white
_MUTED = (170, 162, 154)     # secondary text
_ACCENT = (190, 170, 40)     # teal-gold (BGR of soft teal)
_ACCENT_HOT = (210, 200, 80)
_DANGER = (70, 70, 230)      # announced / urgent
_WARN = (40, 180, 255)       # detection box
_OK = (90, 190, 110)         # live / healthy
_BTN = (56, 120, 110)        # primary button
_BTN_HOVER = (72, 150, 140)
_BTN_ACTIVE = (80, 170, 90)
_BTN_SECONDARY = (70, 62, 56)


@dataclass
class UIState:
    mode: str = "button"  # "button" or "continuous"
    status_message: str = "Ready — click Scan or press Space"
    active_alert: Optional[Alert] = None
    active_alerts: List[Alert] = field(default_factory=list)
    active_detections: List[Detection] = field(default_factory=list)
    detection_timestamp: float = 0.0
    is_trigger_active: bool = False
    trigger_timestamp: float = 0.0
    button_hover: bool = False
    hover_action: Optional[str] = None
    latency_ms: float = 0.0
    fps: float = 0.0
    camera_ok: bool = True


class UIOverlay:
    """Renders a fixed-size BlindAssist application window."""

    APP_W = 1120
    APP_H = 720
    HEADER_H = 64
    FOOTER_H = 48
    SIDEBAR_W = 300
    PAD = 20

    def __init__(self, center_band: float = 0.34):
        self.center_band = center_band
        self._buttons: Dict[str, Tuple[int, int, int, int]] = {}
        self._feed_origin = (0, 0)
        self._feed_size = (640, 480)

    def canvas_size(self) -> Tuple[int, int]:
        return self.APP_W, self.APP_H

    def _feed_rect(self) -> Tuple[int, int, int, int]:
        x1 = self.PAD
        y1 = self.HEADER_H + self.PAD
        x2 = self.APP_W - self.SIDEBAR_W - self.PAD
        y2 = self.APP_H - self.FOOTER_H - self.PAD
        return x1, y1, x2, y2

    def _layout_buttons(self) -> None:
        sx = self.APP_W - self.SIDEBAR_W + 18
        sw = self.SIDEBAR_W - 36
        y = self.HEADER_H + 88
        bh = 48
        gap = 12
        self._buttons = {
            "scan": (sx, y, sx + sw, y + bh),
            "describe": (sx, y + bh + gap, sx + sw, y + 2 * bh + gap),
            "toggle_mode": (sx, y + 2 * (bh + gap), sx + sw, y + 3 * bh + 2 * gap),
        }

    def get_button_rect(self, frame_w: int = 0, frame_h: int = 0) -> Tuple[int, int, int, int]:
        """Primary Scan button bounds in app-canvas coordinates."""
        if not self._buttons:
            self._layout_buttons()
        return self._buttons["scan"]

    def is_point_in_button(self, x: int, y: int, frame_w: int = 0, frame_h: int = 0) -> bool:
        return self.hit_test(x, y) == "scan"

    def hit_test(self, x: int, y: int) -> Optional[str]:
        """Return action id under the cursor, or None."""
        if not self._buttons:
            self._layout_buttons()
        for action, (x1, y1, x2, y2) in self._buttons.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return action
        return None

    # ---- drawing helpers ------------------------------------------------
    @staticmethod
    def _fill_round(img: np.ndarray, x1: int, y1: int, x2: int, y2: int, color, radius: int = 12) -> None:
        r = max(1, min(radius, (x2 - x1) // 2, (y2 - y1) // 2))
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        cv2.circle(img, (x1 + r, y1 + r), r, color, -1, cv2.LINE_AA)
        cv2.circle(img, (x2 - r, y1 + r), r, color, -1, cv2.LINE_AA)
        cv2.circle(img, (x1 + r, y2 - r), r, color, -1, cv2.LINE_AA)
        cv2.circle(img, (x2 - r, y2 - r), r, color, -1, cv2.LINE_AA)

    @staticmethod
    def _put(img, text: str, org, scale=0.55, color=_TEXT, thick=1) -> None:
        cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)

    def _draw_button(
        self,
        canvas: np.ndarray,
        action: str,
        label: str,
        state: UIState,
        primary: bool = False,
    ) -> None:
        x1, y1, x2, y2 = self._buttons[action]
        hovered = state.hover_action == action
        active = state.is_trigger_active and action == "scan"
        if active:
            bg = _BTN_ACTIVE
        elif hovered and primary:
            bg = _BTN_HOVER
        elif primary:
            bg = _BTN
        elif hovered:
            bg = (88, 78, 70)
        else:
            bg = _BTN_SECONDARY
        self._fill_round(canvas, x1, y1, x2, y2, bg, radius=14)
        border = _ACCENT_HOT if hovered or active else _BORDER
        cv2.rectangle(canvas, (x1, y1), (x2, y2), border, 1, cv2.LINE_AA)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 2)
        tx = x1 + (x2 - x1 - tw) // 2
        ty = y1 + (y2 - y1 + th) // 2
        self._put(canvas, label, (tx, ty), 0.58, _TEXT, 2)

    def draw_splash(self, message: str, detail: str = "") -> np.ndarray:
        """Startup / loading screen shown before the camera loop."""
        canvas = np.full((self.APP_H, self.APP_W, 3), _BG, dtype=np.uint8)
        # soft accent band
        band = canvas.copy()
        cv2.rectangle(band, (0, self.APP_H // 2 - 120), (self.APP_W, self.APP_H // 2 + 140), _PANEL, -1)
        cv2.addWeighted(band, 0.55, canvas, 0.45, 0, canvas)

        title = "BlindAssist"
        (tw, th), _ = cv2.getTextSize(title, cv2.FONT_HERSHEY_SIMPLEX, 1.6, 3)
        self._put(canvas, title, ((self.APP_W - tw) // 2, self.APP_H // 2 - 36), 1.6, _TEXT, 3)
        subtitle = "Smart Blind Assistance System"
        (sw, _), _ = cv2.getTextSize(subtitle, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 1)
        self._put(canvas, subtitle, ((self.APP_W - sw) // 2, self.APP_H // 2 + 8), 0.7, _MUTED, 1)

        (mw, _), _ = cv2.getTextSize(message, cv2.FONT_HERSHEY_SIMPLEX, 0.62, 1)
        self._put(canvas, message, ((self.APP_W - mw) // 2, self.APP_H // 2 + 58), 0.62, _ACCENT_HOT, 1)
        if detail:
            (dw, _), _ = cv2.getTextSize(detail, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
            self._put(canvas, detail, ((self.APP_W - dw) // 2, self.APP_H // 2 + 88), 0.48, _MUTED, 1)

        # progress bar track
        bar_w = 360
        bar_x = (self.APP_W - bar_w) // 2
        bar_y = self.APP_H // 2 + 118
        self._fill_round(canvas, bar_x, bar_y, bar_x + bar_w, bar_y + 8, _PANEL_ALT, 4)
        pulse = int((time.time() * 2.2) % 1.0 * (bar_w - 80))
        self._fill_round(canvas, bar_x + pulse, bar_y, bar_x + pulse + 80, bar_y + 8, _ACCENT, 4)
        return canvas

    def draw(self, frame: np.ndarray, state: UIState) -> np.ndarray:
        self._layout_buttons()
        now = time.time()
        if state.is_trigger_active and (now - state.trigger_timestamp > 0.5):
            state.is_trigger_active = False

        canvas = np.full((self.APP_H, self.APP_W, 3), _BG, dtype=np.uint8)
        self._draw_header(canvas, state)
        self._draw_feed(canvas, frame, state, now)
        self._draw_sidebar(canvas, state)
        self._draw_footer(canvas, state)
        return canvas

    def _draw_header(self, canvas: np.ndarray, state: UIState) -> None:
        cv2.rectangle(canvas, (0, 0), (self.APP_W, self.HEADER_H), _PANEL, -1)
        cv2.line(canvas, (0, self.HEADER_H - 1), (self.APP_W, self.HEADER_H - 1), _BORDER, 1)

        self._put(canvas, "BlindAssist", (self.PAD, 40), 0.95, _TEXT, 2)
        self._put(canvas, "v1", (self.PAD + 168, 40), 0.45, _MUTED, 1)

        # live pill
        live_color = _OK if state.camera_ok else _DANGER
        live_label = "LIVE" if state.camera_ok else "NO CAMERA"
        pill_x = self.PAD + 210
        self._fill_round(canvas, pill_x, 18, pill_x + 108, 46, _PANEL_ALT, 12)
        cv2.circle(canvas, (pill_x + 18, 32), 5, live_color, -1, cv2.LINE_AA)
        self._put(canvas, live_label, (pill_x + 32, 38), 0.48, live_color, 1)

        # mode badge
        mode_label = "BUTTON MODE" if state.mode == "button" else "CONTINUOUS"
        (mw, _), _ = cv2.getTextSize(mode_label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        mx = self.APP_W - self.SIDEBAR_W - mw - 36
        self._fill_round(canvas, mx - 14, 18, mx + mw + 14, 46, _PANEL_ALT, 12)
        self._put(canvas, mode_label, (mx, 38), 0.5, _ACCENT_HOT, 1)

        # metrics
        if state.latency_ms > 0:
            perf = f"{state.latency_ms:.0f} ms"
            if state.fps > 0:
                perf += f"  ·  {state.fps:.1f} fps"
            (pw, _), _ = cv2.getTextSize(perf, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            self._put(canvas, perf, (self.APP_W - self.PAD - pw, 38), 0.5, _MUTED, 1)

    def _draw_feed(self, canvas: np.ndarray, frame: np.ndarray, state: UIState, now: float) -> None:
        fx1, fy1, fx2, fy2 = self._feed_rect()
        self._fill_round(canvas, fx1 - 4, fy1 - 4, fx2 + 4, fy2 + 4, _BORDER, 16)
        self._fill_round(canvas, fx1, fy1, fx2, fy2, (18, 16, 14), 14)

        feed_w = fx2 - fx1
        feed_h = fy2 - fy1
        annotated = self._annotate_frame(frame, state, now)
        fitted = self._fit_frame(annotated, feed_w, feed_h)
        fh, fw = fitted.shape[:2]
        ox = fx1 + (feed_w - fw) // 2
        oy = fy1 + (feed_h - fh) // 2
        canvas[oy:oy + fh, ox:ox + fw] = fitted
        self._feed_origin = (ox, oy)
        self._feed_size = (fw, fh)

        # zone labels over the fitted feed
        half_band = self.center_band / 2.0
        left_bound = ox + int(fw * (0.5 - half_band))
        right_bound = ox + int(fw * (0.5 + half_band))
        guide = (120, 114, 108)
        cv2.line(canvas, (left_bound, oy + 28), (left_bound, oy + fh - 20), guide, 1, cv2.LINE_AA)
        cv2.line(canvas, (right_bound, oy + 28), (right_bound, oy + fh - 20), guide, 1, cv2.LINE_AA)
        self._put(canvas, "LEFT", (ox + 12, oy + 24), 0.42, guide, 1)
        self._put(canvas, "AHEAD", (ox + fw // 2 - 28, oy + 24), 0.42, guide, 1)
        self._put(canvas, "RIGHT", (ox + fw - 58, oy + 24), 0.42, guide, 1)

    def _annotate_frame(self, frame: np.ndarray, state: UIState, now: float) -> np.ndarray:
        output = frame.copy()
        if not (state.active_detections and (now - state.detection_timestamp < 3.0)):
            return output

        spoken = {
            id(a.detection): a
            for a in (state.active_alerts or ([state.active_alert] if state.active_alert else []))
        }
        for d in state.active_detections:
            alert = spoken.get(id(d))
            box_color = _DANGER if alert else _WARN
            cv2.rectangle(output, (d.x1, d.y1), (d.x2, d.y2), box_color, 2)
            label = f"{d.class_name} {int(d.confidence * 100)}%"
            if alert is not None:
                if alert.distance_m is not None:
                    label += f"  ~{alert.distance_m:.1f}m"
                if alert.approaching:
                    label += "  APPROACHING"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            lbl_y1 = max(0, d.y1 - th - 8)
            cv2.rectangle(output, (d.x1, lbl_y1), (d.x1 + tw + 10, d.y1), box_color, -1)
            cv2.putText(
                output, label, (d.x1 + 5, d.y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA,
            )
        return output

    @staticmethod
    def _fit_frame(frame: np.ndarray, max_w: int, max_h: int) -> np.ndarray:
        h, w = frame.shape[:2]
        scale = min(max_w / w, max_h / h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        if (nw, nh) == (w, h):
            return frame
        return cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA)

    def _draw_sidebar(self, canvas: np.ndarray, state: UIState) -> None:
        sx = self.APP_W - self.SIDEBAR_W
        cv2.rectangle(canvas, (sx, self.HEADER_H), (self.APP_W, self.APP_H - self.FOOTER_H), _PANEL, -1)
        cv2.line(canvas, (sx, self.HEADER_H), (sx, self.APP_H - self.FOOTER_H), _BORDER, 1)

        self._put(canvas, "CONTROLS", (sx + 18, self.HEADER_H + 36), 0.52, _MUTED, 1)
        self._put(canvas, "Click a button or use the keyboard", (sx + 18, self.HEADER_H + 58), 0.42, _MUTED, 1)

        scan_label = "Scanning..." if state.is_trigger_active else "Scan Now"
        if state.mode == "continuous" and not state.is_trigger_active:
            scan_label = "Scan Now"
        self._draw_button(canvas, "scan", scan_label, state, primary=True)
        self._draw_button(canvas, "describe", "Describe Scene", state)
        mode_label = "Switch to Continuous" if state.mode == "button" else "Switch to Button"
        self._draw_button(canvas, "toggle_mode", mode_label, state)

        # last alert card
        card_y = self.HEADER_H + 280
        self._put(canvas, "LAST ANNOUNCEMENT", (sx + 18, card_y), 0.48, _MUTED, 1)
        cy1 = card_y + 14
        cy2 = cy1 + 110
        self._fill_round(canvas, sx + 14, cy1, self.APP_W - 14, cy2, _PANEL_ALT, 12)
        alert_text = self._wrap_status(state.status_message, 28)
        ty = cy1 + 32
        for line in alert_text[:4]:
            self._put(canvas, line, (sx + 28, ty), 0.48, _TEXT, 1)
            ty += 22

        # shortcuts
        help_y = cy2 + 36
        self._put(canvas, "SHORTCUTS", (sx + 18, help_y), 0.48, _MUTED, 1)
        rows = [
            ("Space / Enter", "Scan"),
            ("D", "Describe"),
            ("M", "Toggle mode"),
            ("H", "Help"),
            ("Q / Esc", "Quit"),
        ]
        yy = help_y + 28
        for key, action in rows:
            self._put(canvas, key, (sx + 18, yy), 0.42, _ACCENT_HOT, 1)
            self._put(canvas, action, (sx + 150, yy), 0.42, _TEXT, 1)
            yy += 24

    def _draw_footer(self, canvas: np.ndarray, state: UIState) -> None:
        y1 = self.APP_H - self.FOOTER_H
        cv2.rectangle(canvas, (0, y1), (self.APP_W, self.APP_H), _PANEL, -1)
        cv2.line(canvas, (0, y1), (self.APP_W, y1), _BORDER, 1)
        msg = state.status_message or "Ready"
        if len(msg) > 96:
            msg = msg[:93] + "..."
        self._put(canvas, msg, (self.PAD, y1 + 30), 0.55, _TEXT, 1)
        hint = "Close window or press Q to quit"
        (hw, _), _ = cv2.getTextSize(hint, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
        self._put(canvas, hint, (self.APP_W - self.PAD - hw, y1 + 30), 0.42, _MUTED, 1)

    @staticmethod
    def _wrap_status(text: str, width: int) -> List[str]:
        words = (text or "").split()
        if not words:
            return ["Ready"]
        lines: List[str] = []
        current = words[0]
        for word in words[1:]:
            trial = f"{current} {word}"
            if len(trial) <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
        return lines
