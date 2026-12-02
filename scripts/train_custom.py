"""Fine-tunes YOLOv8n on a custom dataset to add classes COCO doesn't have
(stairs, door, pothole, curb, ...).

1. Get a YOLO-format dataset (e.g. export "stairs" / "door" datasets from
   Roboflow Universe as "YOLOv8"), which comes with a data.yaml listing the
   class names and train/val image folders.
2. Train:
       python scripts/train_custom.py --data path/to/data.yaml --epochs 50
3. The best weights are copied to models/custom_<name>.pt. Add that path to
   model.extra_weights in config/config.yaml and map the class names, e.g.
       alerts:
         class_map:
           stairs: [stairs]
         priority_map:
           stairs: 90
         object_heights_m: {}   # leave unset if the height varies a lot
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="dataset data.yaml")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="cpu", help="'0' for the first GPU (strongly recommended)")
    parser.add_argument("--name", default="hazards")
    parser.add_argument("--base", default=str(ROOT / "models" / "yolov8n.pt"))
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.base)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        device=args.device,
        project=str(ROOT / "runs"),
        name=args.name,
        exist_ok=True,
    )
    best = ROOT / "runs" / args.name / "weights" / "best.pt"
    if not best.exists():
        print("FAILED: training produced no best.pt")
        return 1
    target = ROOT / "models" / f"custom_{args.name}.pt"
    shutil.copy(best, target)
    print(f"Saved {target}\nClasses: {YOLO(str(target)).names}")
    print("Add it to model.extra_weights in config/config.yaml and map the classes in alerts.class_map.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
