"""Camera Manager - opens the video device, reads frames, handles reconnection."""
from __future__ import annotations

import time
from typing import Optional

import cv2
import numpy as np

from .config_manager import CameraConfig
from .logger import get_logger

log = get_logger("camera_manager")


class CameraManager:
    def __init__(self, cfg: CameraConfig):
        self.cfg = cfg
        self._cap: Optional[cv2.VideoCapture] = None

    def open(self) -> bool:
        backend = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY
        cap = cv2.VideoCapture(self.cfg.device_index, backend)
        if not cap.isOpened():
            # fall back to default backend in case CAP_DSHOW isn't supported for this device
            cap = cv2.VideoCapture(self.cfg.device_index)
        if not cap.isOpened():
            log.error("Failed to open camera at device_index=%s", self.cfg.device_index)
            return False

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg.height)
        self._cap = cap
        actual = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        if actual != (self.cfg.width, self.cfg.height):
            log.warning(
                "Camera ignored requested %sx%s and is delivering %sx%s",
                self.cfg.width, self.cfg.height, actual[0], actual[1],
            )
        log.info("Camera opened (device_index=%s, %sx%s)", self.cfg.device_index, *actual)
        return True

    def is_open(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    def read_frame(self) -> Optional[np.ndarray]:
        if not self.is_open():
            return None
        ok, frame = self._cap.read()
        if not ok:
            return None
        return frame

    def reconnect(self) -> bool:
        log.warning("Attempting camera reconnect...")
        self.release()
        for attempt in range(1, self.cfg.reconnect_attempts + 1):
            if self.open():
                log.info("Camera reconnected on attempt %d", attempt)
                return True
            time.sleep(self.cfg.reconnect_delay_sec)
        log.error("Camera reconnect failed after %d attempts", self.cfg.reconnect_attempts)
        return False

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
            log.info("Camera released")

    def __enter__(self) -> "CameraManager":
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()
