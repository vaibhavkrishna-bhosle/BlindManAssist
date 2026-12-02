"""Lightweight IoU tracker - links detections across inferences so the system
can tell when an object is getting closer ("approaching").

No extra dependencies: greedy IoU matching within the same category, with a
short history of box sizes per track.
"""
from __future__ import annotations

import itertools
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple

from .detection_engine import Detection


def iou(a: Detection, b: Detection) -> float:
    ix1, iy1 = max(a.x1, b.x1), max(a.y1, b.y1)
    ix2, iy2 = min(a.x2, b.x2), min(a.y2, b.y2)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = (a.x2 - a.x1) * (a.y2 - a.y1)
    area_b = (b.x2 - b.x1) * (b.y2 - b.y1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


@dataclass
class Track:
    track_id: int
    category: str
    last: Detection
    last_seen: float
    # (timestamp, normalized box area)
    history: Deque[Tuple[float, float]] = field(default_factory=lambda: deque(maxlen=30))

    def growth_ratio(self, now: float, window: float, min_span: float) -> Optional[float]:
        """Box-area ratio now vs. the oldest sample within `window` seconds; None if too little history."""
        samples = [(t, a) for t, a in self.history if now - t <= window]
        if len(samples) < 2:
            return None
        (t0, a0), (t1, a1) = samples[0], samples[-1]
        if t1 - t0 < min_span or a0 <= 0:
            return None
        return a1 / a0


class SimpleTracker:
    def __init__(
        self,
        ttl_sec: float = 1.5,
        iou_threshold: float = 0.2,
        approach_ratio: float = 1.3,
        window_sec: float = 1.2,
        min_span_sec: float = 0.3,
    ):
        self.ttl_sec = ttl_sec
        self.iou_threshold = iou_threshold
        self.approach_ratio = approach_ratio
        self.window_sec = window_sec
        self.min_span_sec = min_span_sec
        self.tracks: Dict[int, Track] = {}
        self._ids = itertools.count(1)

    def update(self, items: List[Tuple[str, Detection]], now: float) -> List[Track]:
        """Matches (category, detection) pairs to tracks; returns the track for each item, in order."""
        # drop stale tracks
        for tid in [tid for tid, t in self.tracks.items() if now - t.last_seen > self.ttl_sec]:
            del self.tracks[tid]

        # greedy matching, best IoU first
        pairs = []
        for idx, (category, det) in enumerate(items):
            for tid, track in self.tracks.items():
                if track.category != category:
                    continue
                score = iou(det, track.last)
                if score >= self.iou_threshold:
                    pairs.append((score, idx, tid))
        pairs.sort(reverse=True)

        assigned: Dict[int, int] = {}
        used_tracks = set()
        for _, idx, tid in pairs:
            if idx in assigned or tid in used_tracks:
                continue
            assigned[idx] = tid
            used_tracks.add(tid)

        result: List[Track] = []
        for idx, (category, det) in enumerate(items):
            tid = assigned.get(idx)
            if tid is None:
                tid = next(self._ids)
                self.tracks[tid] = Track(track_id=tid, category=category, last=det, last_seen=now)
            track = self.tracks[tid]
            track.last = det
            track.last_seen = now
            track.history.append((now, det.box_area_norm))
            result.append(track)
        return result

    def is_approaching(self, track: Track, now: float) -> bool:
        ratio = track.growth_ratio(now, self.window_sec, self.min_span_sec)
        return ratio is not None and ratio >= self.approach_ratio

    def reset(self) -> None:
        self.tracks.clear()
