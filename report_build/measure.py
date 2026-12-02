"""Measurement run for the report. Exercises the real pipeline (config -> model ->
preprocessing -> alert manager -> phrases) on the two sample images that ship with
the ultralytics package, without opening the webcam or playing audio.
Writes report_build/measurements.json.
"""
import json
import os
import statistics
import sys
import time
from pathlib import Path

os.environ.setdefault("YOLO_OFFLINE", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
import ultralytics

from blind_assist.alert_manager import AlertManager
from blind_assist.config_manager import load_config
from blind_assist.detection_engine import DetectionEngine
from blind_assist.main import compose_announcement
from blind_assist.phrases import build_scene_summary
from blind_assist.preprocessing import prepare_for_inference

ASSETS = Path(ultralytics.__file__).parent / "assets"
out = {}

cfg = load_config()
t0 = time.perf_counter()
engine = DetectionEngine(cfg.model)
out["model_load_s"] = round(time.perf_counter() - t0, 2)
out["model_classes"] = len(engine.class_names)
t0 = time.perf_counter()
engine.warm_up()
out["warmup_s"] = round(time.perf_counter() - t0, 2)
am = AlertManager(cfg.alerts, vertical_fov_deg=cfg.camera.vertical_fov_deg)
out["unknown_class_names"] = am.unknown_class_names(engine.class_names)
out["weights_bytes"] = os.path.getsize(cfg.model.weights_path)

images = {}
for name in ("bus.jpg", "zidane.jpg"):
    images[name] = cv2.imread(str(ASSETS / name))

# --- detections, alerts and phrases per image
out["images"] = {}
for name, img in images.items():
    frame = prepare_for_inference(img)
    dets = engine.detect(frame)
    rel = am.filter_by_class(dets)
    am.tracker.reset()
    alerts = am.build_alerts(rel)
    am2 = AlertManager(cfg.alerts, vertical_fov_deg=cfg.camera.vertical_fov_deg)
    chosen = am2.select_alerts(am2.filter_by_class(dets), bypass_cooldown=True)
    out["images"][name] = {
        "shape": list(img.shape),
        "detections": [
            {"class": d.class_name, "conf": round(d.confidence, 2), "box": [d.x1, d.y1, d.x2, d.y2]} for d in dets
        ],
        "relevant": len(rel),
        "alerts": [
            {
                "category": a.class_name, "direction": a.direction, "proximity": a.proximity,
                "distance_m": None if a.distance_m is None else round(a.distance_m, 2),
                "priority": a.priority, "conf": round(a.confidence, 2),
                "box_area_norm": round(a.detection.box_area_norm, 3),
                "touches_edge": a.detection.touches_vertical_edge(),
            }
            for a in alerts
        ],
        "announcement_en": compose_announcement(chosen, "en", True),
        "announcement_hi": compose_announcement(chosen, "hi", True),
        "announcement_pa": compose_announcement(chosen, "pa", True),
        "scene_summary_en": build_scene_summary([(a.class_name, a.direction) for a in alerts], "en"),
    }

# --- latency by imgsz (detect() only, model latency as the app measures it)
def lat(imgsz, frame, n=30):
    engine.cfg.imgsz = imgsz
    engine.warm_up()
    vals = []
    for _ in range(n):
        engine.detect(frame)
        vals.append(engine.last_latency_ms)
    s = sorted(vals)
    return {"median_ms": round(statistics.median(s), 1), "p95_ms": round(s[int(len(s) * 0.95) - 1], 1),
            "max_ms": round(s[-1], 1), "min_ms": round(s[0], 1), "runs": n}

out["latency"] = {}
for imgsz in (640, 416, 320):
    out["latency"][str(imgsz)] = {name: lat(imgsz, prepare_for_inference(img)) for name, img in images.items()}
engine.cfg.imgsz = 640

# detections count by imgsz on bus.jpg
out["dets_by_imgsz"] = {}
for imgsz in (640, 416, 320):
    engine.cfg.imgsz = imgsz
    for name, img in images.items():
        d = engine.detect(prepare_for_inference(img))
        out["dets_by_imgsz"][f"{imgsz}:{name}"] = [f"{x.class_name} {x.confidence:.2f}" for x in d]
engine.cfg.imgsz = 640

# --- alert-manager-only cost (no model) on bus.jpg detections
dets_bus = engine.detect(prepare_for_inference(images["bus.jpg"]))
t0 = time.perf_counter()
for _ in range(1000):
    am.tracker.reset()
    am.build_alerts(am.filter_by_class(dets_bus))
out["alert_manager_us_per_call"] = round((time.perf_counter() - t0) / 1000 * 1e6, 1)

# --- synthetic approach: centred zoom into bus.jpg, simulated 0.2 s between frames
clock = {"t": 0.0}
am3 = AlertManager(cfg.alerts, time_fn=lambda: clock["t"], vertical_fov_deg=cfg.camera.vertical_fov_deg)
img = images["bus.jpg"]
h, w = img.shape[:2]
seq = []
for i, zoom in enumerate([1.0, 1.1, 1.2, 1.3, 1.45, 1.6]):
    cw, ch = int(w / zoom), int(h / zoom)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    crop = cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h))
    clock["t"] = i * 0.2
    dets = engine.detect(prepare_for_inference(crop))
    chosen = am3.select_alerts(am3.filter_by_class(dets))
    for a in chosen:
        am3.mark_announced(a)
    allal = am3.build_alerts  # noqa
    seq.append({
        "t": round(clock["t"], 1), "zoom": zoom,
        "spoken": compose_announcement(chosen, "en", True) or "(nothing - cooldown)",
        "bus": [
            {"area": round(d.box_area_norm, 3), "conf": round(d.confidence, 2)}
            for d in dets if d.class_name == "bus"
        ],
    })
out["approach_sequence"] = seq

# write a zoom video for scripts/benchmark.py --video
vid = HERE / "bus_zoom.mp4"
vw = cv2.VideoWriter(str(vid), cv2.VideoWriter_fourcc(*"mp4v"), 10, (w, h))
for i in range(100):
    zoom = 1.0 + 0.6 * i / 99
    cw, ch = int(w / zoom), int(h / zoom)
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    vw.write(cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h)))
vw.release()
out["benchmark_video"] = str(vid.name)

(HERE / "measurements.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=1, ensure_ascii=False))
