"""Appendix A validation step: confirm camera access and successful model loading.

Run this before the full app to catch environment issues (wrong camera index,
missing model weights, etc.) in isolation.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from blind_assist.camera_manager import CameraManager
from blind_assist.config_manager import load_config
from blind_assist.detection_engine import DetectionEngine


def main() -> int:
    cfg = load_config()

    print(f"Opening camera at device_index={cfg.camera.device_index} ...")
    camera = CameraManager(cfg.camera)
    if not camera.open():
        print("FAILED: could not open camera. Try a different camera.device_index in config.yaml.")
        return 1

    frame = camera.read_frame()
    camera.release()
    if frame is None:
        print("FAILED: camera opened but no frame was read.")
        return 1
    print(f"OK: captured a frame of shape {frame.shape}")

    print(f"Loading detection model from {cfg.model.weights_path} ...")
    print("(first run downloads yolov8n.pt automatically - needs internet once)")
    engine = DetectionEngine(cfg.model)
    engine.warm_up()
    detections = engine.detect(frame)
    print(f"OK: model loaded and ran inference. Found {len(detections)} object(s) in the test frame.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
