"""Detection Engine - loads YOLOv8n (plus optional custom-trained models) via
ultralytics and runs inference per frame.

Extra weights let you add classes COCO doesn't have (stairs, door, pothole,
curb...). Train one with scripts/train_custom.py, list it under
`model.extra_weights`, and map its class names in `alerts.class_map`.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Set

import numpy as np

from .config_manager import ModelConfig
from .logger import get_logger

log = get_logger("detection_engine")


@dataclass
class Detection:
    class_name: str
    confidence: float
    x1: int
    y1: int
    x2: int
    y2: int
    frame_w: int
    frame_h: int

    @property
    def center_x_norm(self) -> float:
        cx = (self.x1 + self.x2) / 2.0
        return cx / self.frame_w if self.frame_w else 0.0

    @property
    def box_area_norm(self) -> float:
        area = max(0, self.x2 - self.x1) * max(0, self.y2 - self.y1)
        frame_area = self.frame_w * self.frame_h
        return area / frame_area if frame_area else 0.0

    @property
    def box_height(self) -> int:
        return max(0, self.y2 - self.y1)

    def touches_vertical_edge(self, margin: int = 3) -> bool:
        """True if the box is cut off by the top or bottom of the frame (its full height isn't visible)."""
        return self.y1 <= margin or self.y2 >= self.frame_h - margin


def _names_dict(names) -> Dict[int, str]:
    if isinstance(names, dict):
        return {int(k): str(v) for k, v in names.items()}
    return {i: str(n) for i, n in enumerate(names)}


def parse_boxes(boxes: Iterable, names: Dict[int, str], frame_w: int, frame_h: int) -> List[Detection]:
    """Converts ultralytics Boxes into Detections (split out so it can be tested without a model)."""
    detections: List[Detection] = []
    for box in boxes:
        cls_id = int(box.cls[0])
        x1, y1, x2, y2 = (int(round(float(v))) for v in box.xyxy[0])
        detections.append(
            Detection(
                class_name=names.get(cls_id, str(cls_id)),
                confidence=float(box.conf[0]),
                x1=max(0, x1),
                y1=max(0, y1),
                x2=min(frame_w, x2),
                y2=min(frame_h, y2),
                frame_w=frame_w,
                frame_h=frame_h,
            )
        )
    return detections


class DetectionEngine:
    def __init__(self, cfg: ModelConfig):
        self.cfg = cfg
        from ultralytics import YOLO  # imported lazily so config/alert logic works without torch installed

        self.models = []
        for path in [cfg.weights_path, *cfg.extra_weights]:
            model = YOLO(path)
            self.models.append((model, _names_dict(model.names)))
            log.info("Loaded weights %s (%d classes)", path, len(model.names))
        self.last_latency_ms = 0.0

    @property
    def class_names(self) -> Set[str]:
        return {n for _, names in self.models for n in names.values()}

    def _predict(self, model, frame: np.ndarray):
        return model.predict(
            frame,
            conf=self.cfg.confidence,
            iou=self.cfg.iou,
            device=self.cfg.device,
            imgsz=self.cfg.imgsz,
            verbose=False,
        )

    def warm_up(self) -> None:
        """Runs one dummy inference per model so the first real frame isn't slowed by load cost."""
        dummy = np.zeros((self.cfg.imgsz, self.cfg.imgsz, 3), dtype=np.uint8)
        for model, _ in self.models:
            try:
                self._predict(model, dummy)
            except Exception:
                log.exception("Model warm-up failed (continuing anyway)")
                return
        log.info("Model warm-up complete")

    def detect(self, frame: np.ndarray) -> List[Detection]:
        start = time.perf_counter()
        frame_h, frame_w = frame.shape[0], frame.shape[1]
        detections: List[Detection] = []
        for model, names in self.models:
            results = self._predict(model, frame)
            if results:
                detections.extend(parse_boxes(results[0].boxes, names, frame_w, frame_h))
        self.last_latency_ms = (time.perf_counter() - start) * 1000.0
        log.debug("Detected %d objects in %.0f ms", len(detections), self.last_latency_ms)
        return detections
