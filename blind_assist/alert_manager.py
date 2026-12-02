"""Alert Manager - filters detections, estimates direction / distance /
proximity, tracks objects to spot ones that are approaching, ranks importance,
and suppresses repeat announcements via a cooldown that is overridden when a
hazard gets more dangerous.

This module has no camera/model/audio dependency, so it is the primary
target for automated tests.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from .config_manager import AlertConfig
from .detection_engine import Detection
from .logger import get_logger
from .tracker import SimpleTracker

log = get_logger("alert_manager")

Direction = str  # "left" | "center" | "right"
Proximity = str  # "near" | "medium" | "far"

PROXIMITY_RANK = {"far": 0, "medium": 1, "near": 2}
DEFAULT_VERTICAL_FOV_DEG = 48.0


@dataclass
class Alert:
    class_name: str
    direction: Direction
    proximity: Proximity
    priority: float
    confidence: float
    detection: Detection
    distance_m: Optional[float] = None
    approaching: bool = False
    track_id: Optional[int] = None

    @property
    def urgent(self) -> bool:
        return self.proximity == "near" or self.approaching


@dataclass
class _Announced:
    time: float
    proximity_rank: int
    approaching: bool
    direction: Direction


class AlertManager:
    def __init__(
        self,
        cfg: AlertConfig,
        time_fn: Callable[[], float] = time.time,
        vertical_fov_deg: float = DEFAULT_VERTICAL_FOV_DEG,
    ):
        self.cfg = cfg
        self._time_fn = time_fn
        self.vertical_fov_deg = vertical_fov_deg
        self._last_announced: Dict[Tuple[str, str], _Announced] = {}
        self._coco_to_category: Dict[str, str] = {
            coco_name: category
            for category, coco_names in cfg.class_map.items()
            for coco_name in coco_names
        }
        self.tracker = SimpleTracker(ttl_sec=cfg.track_ttl_sec, approach_ratio=cfg.approach_ratio)

    # ---- classification -------------------------------------------------
    def _category_for(self, class_name: str) -> Optional[str]:
        return self._coco_to_category.get(class_name)

    def unknown_class_names(self, model_class_names) -> List[str]:
        """class_map names that no loaded model can produce (typos or missing custom weights)."""
        return sorted(set(self._coco_to_category) - set(model_class_names))

    def filter_by_class(self, detections: List[Detection]) -> List[Detection]:
        """Keeps only detections whose class is in the configured allowlist (class_map)."""
        return [d for d in detections if self._category_for(d.class_name) is not None]

    # ---- geometry -------------------------------------------------------
    def estimate_direction(self, d: Detection) -> Direction:
        half_band = self.cfg.center_band / 2.0
        cx = d.center_x_norm
        if cx < 0.5 - half_band:
            return "left"
        if cx > 0.5 + half_band:
            return "right"
        return "center"

    def estimate_distance(self, d: Detection, category: Optional[str] = None) -> Optional[float]:
        """Pinhole-camera estimate: distance = real_height * focal_px / box_height_px.

        Returns None when the category's real height is unknown or the box is
        cut off by the frame edge (then only part of the object is visible and
        the number would be wrong)."""
        category = category or self._category_for(d.class_name)
        heights = self.cfg.object_heights_m
        # a specific model class (e.g. "bus") overrides its category's height (e.g. "vehicle")
        real_h = heights.get(d.class_name) or (heights.get(category) if category else None)
        if not real_h or d.box_height <= 0 or d.frame_h <= 0 or d.touches_vertical_edge():
            return None
        focal_px = (d.frame_h / 2.0) / math.tan(math.radians(self.vertical_fov_deg) / 2.0)
        return real_h * focal_px / d.box_height

    def _area_proximity(self, d: Detection) -> Proximity:
        area = d.box_area_norm
        if area >= self.cfg.proximity_thresholds["near"]:
            return "near"
        if area >= self.cfg.proximity_thresholds["medium"]:
            return "medium"
        return "far"

    def estimate_proximity(self, d: Detection, distance_m: Optional[float] = None) -> Proximity:
        """Distance thresholds when a distance estimate exists, else the box-area heuristic
        (which also covers objects cut off by the frame edge - typically the closest ones)."""
        if distance_m is None:
            return self._area_proximity(d)
        th = self.cfg.distance_thresholds_m
        return "near" if distance_m <= th["near"] else "medium" if distance_m <= th["medium"] else "far"

    def compute_priority(
        self, d: Detection, direction: Direction, proximity: Proximity, approaching: bool = False
    ) -> float:
        category = self._category_for(d.class_name)
        base = self.cfg.priority_map.get(category, 10)
        proximity_bonus = {"near": 30, "medium": 15, "far": 0}[proximity]
        center_bonus = 10 if direction == "center" else 0
        approach_bonus = 25 if approaching else 0
        return base + proximity_bonus + center_bonus + approach_bonus

    # ---- cooldown -------------------------------------------------------
    def _cooldown_for(self, category: str) -> float:
        return self.cfg.cooldown_seconds.get(category, self.cfg.default_cooldown)

    def is_in_cooldown(self, category: str, direction: Direction) -> bool:
        last = self._last_announced.get((category, direction))
        if last is None:
            return False
        return (self._time_fn() - last.time) < self._cooldown_for(category)

    def _escalated(self, alert: Alert) -> bool:
        """True if the hazard got more dangerous since it was last announced -> speak despite cooldown."""
        last = self._last_announced.get((alert.class_name, alert.direction))
        if last is None:
            return True
        if PROXIMITY_RANK[alert.proximity] > last.proximity_rank:
            return True
        return alert.approaching and not last.approaching

    def mark_announced(self, alert: Alert) -> None:
        self._last_announced[(alert.class_name, alert.direction)] = _Announced(
            time=self._time_fn(),
            proximity_rank=PROXIMITY_RANK[alert.proximity],
            approaching=alert.approaching,
            direction=alert.direction,
        )

    # ---- selection ------------------------------------------------------
    def build_alerts(self, detections: List[Detection]) -> List[Alert]:
        """All candidate alerts (tracked, sorted by priority), ignoring cooldown."""
        now = self._time_fn()
        items = [(self._category_for(d.class_name), d) for d in detections]
        items = [(c, d) for c, d in items if c is not None]
        tracks = self.tracker.update(items, now)

        candidates: List[Alert] = []
        for (category, d), track in zip(items, tracks):
            direction = self.estimate_direction(d)
            distance = self.estimate_distance(d, category)
            proximity = self.estimate_proximity(d, distance)
            approaching = self.tracker.is_approaching(track, now)
            candidates.append(
                Alert(
                    class_name=category,
                    direction=direction,
                    proximity=proximity,
                    priority=self.compute_priority(d, direction, proximity, approaching),
                    confidence=d.confidence,
                    detection=d,
                    distance_m=distance,
                    approaching=approaching,
                    track_id=track.track_id,
                )
            )
        candidates.sort(key=lambda a: a.priority, reverse=True)
        return candidates

    def select_alerts(
        self,
        detections: List[Detection],
        bypass_cooldown: bool = False,
        max_alerts: Optional[int] = None,
    ) -> List[Alert]:
        """Picks up to `max_alerts` alerts to speak, one per (category, direction)."""
        limit = max_alerts or self.cfg.max_announcements
        chosen: List[Alert] = []
        seen = set()
        for alert in self.build_alerts(detections):
            key = (alert.class_name, alert.direction)
            if key in seen:
                continue
            seen.add(key)
            if not bypass_cooldown and self.is_in_cooldown(*key) and not self._escalated(alert):
                log.debug("Suppressed (cooldown): %s %s", *key)
                continue
            chosen.append(alert)
            log.info(
                "Selected alert%s: %s %s (%s, dist=%s, approaching=%s, priority=%.1f, conf=%.2f)",
                " (cooldown bypassed)" if bypass_cooldown else "",
                alert.class_name, alert.direction, alert.proximity,
                f"{alert.distance_m:.1f}m" if alert.distance_m is not None else "n/a",
                alert.approaching, alert.priority, alert.confidence,
            )
            if len(chosen) >= limit:
                break
        return chosen

    def select_alert(self, detections: List[Detection], bypass_cooldown: bool = False) -> Optional[Alert]:
        alerts = self.select_alerts(detections, bypass_cooldown=bypass_cooldown, max_alerts=1)
        return alerts[0] if alerts else None
