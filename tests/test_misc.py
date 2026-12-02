import os
import time

import numpy as np

from blind_assist.alert_manager import Alert
from blind_assist.detection_engine import Detection, parse_boxes
from blind_assist.logger import prune_old_logs
from blind_assist.main import compose_announcement
from blind_assist.preprocessing import is_valid_frame, prepare_for_inference


class FakeBox:
    def __init__(self, cls, conf, xyxy):
        self.cls = [cls]
        self.conf = [conf]
        self.xyxy = [xyxy]


def test_parse_boxes_maps_names_and_clamps():
    boxes = [FakeBox(0, 0.9, [-5.0, 10.4, 700.0, 200.6]), FakeBox(99, 0.5, [1, 1, 2, 2])]
    dets = parse_boxes(boxes, {0: "person"}, 640, 480)
    assert dets[0].class_name == "person"
    assert (dets[0].x1, dets[0].y1, dets[0].x2, dets[0].y2) == (0, 10, 640, 201)
    assert dets[1].class_name == "99"


def test_frame_validation_and_conversion():
    assert not is_valid_frame(None)
    assert not is_valid_frame(np.zeros((0, 0, 3), np.uint8))
    gray = np.zeros((10, 10), np.uint8)
    bgra = np.zeros((10, 10, 4), np.uint8)
    assert is_valid_frame(gray) and is_valid_frame(bgra)
    assert prepare_for_inference(gray).shape == (10, 10, 3)
    assert prepare_for_inference(bgra).shape == (10, 10, 3)


def test_prune_old_logs(tmp_path):
    for i in range(5):
        p = tmp_path / f"session_{i}.log"
        p.write_text("x")
        os.utime(p, (time.time() + i, time.time() + i))
    (tmp_path / "other.txt").write_text("keep")
    assert prune_old_logs(str(tmp_path), keep=2) == 3
    assert sorted(p.name for p in tmp_path.iterdir()) == ["other.txt", "session_3.log", "session_4.log"]


def test_compose_announcement_joins_alerts():
    d = Detection("car", 0.9, 0, 0, 10, 10, 640, 480)
    alerts = [
        Alert("vehicle", "right", "near", 140, 0.9, d, distance_m=1.0, approaching=True),
        Alert("person", "center", "medium", 95, 0.8, d, distance_m=3.2),
    ]
    assert compose_announcement(alerts, "en", speak_distance=True) == (
        "vehicle on the right, 1 meter, close, approaching. person ahead, 3 meters"
    )
    assert compose_announcement(alerts[1:], "en", speak_distance=False) == "person ahead"
