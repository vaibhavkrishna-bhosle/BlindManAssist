import time

import numpy as np

from blind_assist.alert_manager import Alert
from blind_assist.detection_engine import Detection
from blind_assist.ui import UIOverlay, UIState


def test_ui_overlay_button_rect():
    ui = UIOverlay(center_band=0.34)
    x1, y1, x2, y2 = ui.get_button_rect()
    assert 0 <= x1 < x2 <= ui.APP_W
    assert 0 <= y1 < y2 <= ui.APP_H
    assert ui.is_point_in_button((x1 + x2) // 2, (y1 + y2) // 2) is True
    assert ui.is_point_in_button(0, 0) is False
    assert ui.hit_test((x1 + x2) // 2, (y1 + y2) // 2) == "scan"


def test_ui_hit_test_sidebar_actions():
    ui = UIOverlay(center_band=0.34)
    ui.get_button_rect()  # layout buttons
    describe = ui._buttons["describe"]
    toggle = ui._buttons["toggle_mode"]
    assert ui.hit_test((describe[0] + describe[2]) // 2, (describe[1] + describe[3]) // 2) == "describe"
    assert ui.hit_test((toggle[0] + toggle[2]) // 2, (toggle[1] + toggle[3]) // 2) == "toggle_mode"


def test_ui_overlay_draw():
    ui = UIOverlay(center_band=0.34)
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    state = UIState(mode="button", status_message="Test Status")

    d = Detection(
        class_name="person",
        confidence=0.88,
        x1=100,
        y1=100,
        x2=200,
        y2=300,
        frame_w=640,
        frame_h=480,
    )
    alert = Alert(
        class_name="person",
        direction="center",
        proximity="near",
        priority=100,
        confidence=0.88,
        detection=d,
    )
    state.active_alert = alert
    state.active_alerts = [alert]
    state.active_detections = [d]
    state.detection_timestamp = time.time()  # recent, so boxes are actually drawn

    rendered = ui.draw(frame, state)
    assert rendered.shape == (ui.APP_H, ui.APP_W, 3)
    assert rendered.dtype == np.uint8
    assert not np.array_equal(rendered, np.full_like(rendered, rendered[0, 0]))

    # detection boxes are drawn on the source frame, then fitted into the feed
    annotated = ui._annotate_frame(frame, state, time.time())
    assert tuple(annotated[200, 100]) == (70, 70, 230)


def test_ui_splash_screen():
    ui = UIOverlay()
    splash = ui.draw_splash("Loading...", "Please wait")
    assert splash.shape == (ui.APP_H, ui.APP_W, 3)
    assert splash.dtype == np.uint8
