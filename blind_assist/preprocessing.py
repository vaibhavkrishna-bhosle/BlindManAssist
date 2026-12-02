"""Preprocessing Module.

ultralytics' model.predict() does its own resize/letterbox/normalize and maps
boxes back to the original frame, so inference resolution is controlled with
`model.imgsz` rather than by resizing here. This module covers what remains
the caller's job: checking a captured frame is usable and normalising its
format to 3-channel BGR uint8.
"""
from __future__ import annotations

from typing import Optional

import numpy as np


def is_valid_frame(frame: Optional[np.ndarray]) -> bool:
    if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
        return False
    if frame.ndim == 2:
        return True
    return frame.ndim == 3 and frame.shape[2] in (1, 3, 4)


def to_bgr(frame: np.ndarray) -> np.ndarray:
    """Returns a contiguous 3-channel BGR uint8 frame (grayscale/BGRA inputs are converted)."""
    import cv2

    if frame.dtype != np.uint8:
        frame = np.clip(frame, 0, 255).astype(np.uint8)
    if frame.ndim == 2 or (frame.ndim == 3 and frame.shape[2] == 1):
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    elif frame.shape[2] == 4:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
    return np.ascontiguousarray(frame)


def prepare_for_inference(frame: np.ndarray) -> np.ndarray:
    return to_bgr(frame)
