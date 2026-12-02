"""Calibrates camera.vertical_fov_deg so spoken distances are accurate.

Stand a person (or another configured object) at a measured distance in front
of the camera, fully visible from head to toe, then run:

    python scripts/calibrate_fov.py --distance 3.0 --height 1.72

It averages several detections and prints the value to put in config.yaml.
"""
import argparse
import math
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blind_assist.camera_manager import CameraManager
from blind_assist.config_manager import load_config
from blind_assist.detection_engine import DetectionEngine


def fov_from_measurement(box_height_px: float, frame_height_px: int, real_height_m: float, distance_m: float) -> float:
    """Inverse of the pinhole model used in AlertManager.estimate_distance."""
    focal_px = box_height_px * distance_m / real_height_m
    return math.degrees(2 * math.atan((frame_height_px / 2.0) / focal_px))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--distance", type=float, required=True, help="measured distance to the object, meters")
    parser.add_argument("--height", type=float, default=1.7, help="real height of the object, meters")
    parser.add_argument("--class-name", default="person", help="model class name to measure")
    parser.add_argument("--samples", type=int, default=15)
    args = parser.parse_args()

    cfg = load_config()
    camera = CameraManager(cfg.camera)
    if not camera.open():
        print("FAILED: could not open camera")
        return 1
    engine = DetectionEngine(cfg.model)
    engine.warm_up()

    values = []
    deadline = time.time() + 30
    while len(values) < args.samples and time.time() < deadline:
        frame = camera.read_frame()
        if frame is None:
            continue
        dets = [d for d in engine.detect(frame) if d.class_name == args.class_name]
        if not dets:
            continue
        d = max(dets, key=lambda x: x.box_height)
        if d.touches_vertical_edge():
            print("object is cut off by the frame edge - step back so it is fully visible")
            continue
        values.append(fov_from_measurement(d.box_height, d.frame_h, args.height, args.distance))
        print(f"sample {len(values)}: box {d.box_height}px -> fov {values[-1]:.1f} deg")
    camera.release()

    if len(values) < 3:
        print("FAILED: not enough clean detections")
        return 1
    fov = statistics.median(values)
    print(f"\nSet this in config/config.yaml:\n  camera:\n    vertical_fov_deg: {fov:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
