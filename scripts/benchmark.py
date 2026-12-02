"""Measures end-to-end detection latency on this machine (camera or a video file).

    python scripts/benchmark.py                  # 100 frames from the webcam
    python scripts/benchmark.py --video walk.mp4 --frames 300 --imgsz 416

Prints median / p95 / max latency and throughput, to back up (or tune) the
report's real-time claims.
"""
import argparse
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2

from blind_assist.alert_manager import AlertManager
from blind_assist.config_manager import load_config
from blind_assist.detection_engine import DetectionEngine
from blind_assist.preprocessing import is_valid_frame, prepare_for_inference


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", help="video file instead of the webcam")
    parser.add_argument("--frames", type=int, default=100)
    parser.add_argument("--imgsz", type=int, help="override model.imgsz")
    parser.add_argument("--device", help="override model.device, e.g. 0 for GPU")
    args = parser.parse_args()

    cfg = load_config()
    if args.imgsz:
        cfg.model.imgsz = args.imgsz
    if args.device:
        cfg.model.device = args.device

    source = args.video if args.video else cfg.camera.device_index
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print(f"FAILED: cannot open {source}")
        return 1

    engine = DetectionEngine(cfg.model)
    engine.warm_up()
    alerts = AlertManager(cfg.alerts, vertical_fov_deg=cfg.camera.vertical_fov_deg)

    latencies, pipeline, seen = [], [], Counter()
    start = time.perf_counter()
    while len(latencies) < args.frames:
        ok, frame = cap.read()
        if not ok or not is_valid_frame(frame):
            break
        t0 = time.perf_counter()
        dets = engine.detect(prepare_for_inference(frame))
        for a in alerts.build_alerts(alerts.filter_by_class(dets)):
            seen[a.class_name] += 1
        pipeline.append((time.perf_counter() - t0) * 1000)
        latencies.append(engine.last_latency_ms)
    elapsed = time.perf_counter() - start
    cap.release()

    if not latencies:
        print("FAILED: no frames processed")
        return 1
    s = sorted(pipeline)
    print(f"frames: {len(s)}  imgsz: {cfg.model.imgsz}  device: {cfg.model.device}")
    print(f"model latency  median {statistics.median(latencies):.0f} ms")
    print(f"pipeline       median {statistics.median(s):.0f} ms  p95 {s[int(len(s) * 0.95) - 1]:.0f} ms  max {s[-1]:.0f} ms")
    print(f"throughput     {len(s) / elapsed:.1f} frames/s")
    print(f"categories seen: {dict(seen) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
