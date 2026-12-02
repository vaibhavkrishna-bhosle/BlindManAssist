# Smart Blind Assistance System — Prototype

A working implementation of the system described in `Report 9.docx`: a
camera-driven assistive tool that detects mobility-relevant objects in real
time and announces them as short spoken directions ("person ahead, 2
meters", "vehicle on the right, close, approaching").

Pipeline: **camera → preprocessing → YOLOv8n (+ optional custom models) →
tracking / direction / distance / priority / cooldown → offline text-to-speech**.

## Requirements

- Python 3.10+ (verified on 3.14)
- Windows (tested), USB or built-in webcam
- Speakers or earphones

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

`models/yolov8n.pt` is downloaded automatically on first run if missing
(needs internet **once**); after that everything runs offline.

Validate each subsystem before running the full app:

```bash
python scripts/validate_camera.py        # webcam access + model load + inference
python scripts/validate_tts.py           # speech, urgent speech, interruption
python scripts/validate_tts.py --language hi
python scripts/benchmark.py              # latency / fps on this machine
```

## Running

**Easiest:** double-click `run.bat`. It sets up Python deps on first launch,
then opens the BlindAssist app window.

```bash
run.bat                                      # modern app window (recommended)
run.bat --continuous                         # auto-scan
run.bat --language pa                        # Punjabi announcements
python -m blind_assist.main                  # same app, from an activated venv
python -m blind_assist.main --no-preview     # no window; keys are read from the terminal
```

The app window shows the live camera, sidebar controls (Scan / Describe /
Mode), status, and shortcuts. Paths are resolved against the project
directory, so you can launch from anywhere.

### Controls (preview window **or** terminal)

| Key | Action |
|---|---|
| Space / Enter / `c` / `r` / PageDown / → | Scan now and speak the most important hazards |
| `d` / PageUp / ← | Describe everything in view ("2 people ahead, chair on the left") |
| `m` / `b` | Toggle Button ↔ Continuous mode |
| `h` / `?` | Speak the list of controls |
| `q` / Esc / Ctrl+C | Quit (spoken "Shutting down") |

The sidebar buttons also work: **Scan Now**, **Describe Scene**, and
**Switch mode**. Clicks outside those buttons are ignored.

**Physical button:** any USB/Bluetooth *presentation clicker* or foot pedal
that sends PageDown/PageUp works as a scan / describe button with no extra
software. With `--no-preview` the terminal window must have keyboard focus.

### What gets spoken

- **Button mode:** each press announces up to `alerts.max_announcements`
  hazards, highest priority first, or "No obstacles detected"
  (configurable via `interaction.feedback_on_empty`).
- **Continuous mode:** new hazards are announced once, then held back by a
  per-category cooldown, **unless the hazard gets more dangerous** (moves
  from far → medium → near, or starts approaching) — then it is announced
  again immediately. Urgent warnings (near or approaching) interrupt whatever
  is being said, are spoken faster, and are preceded by a short beep.
- **Distance:** estimated from the object's box height and its typical real
  height (pinhole camera model). Objects cut off by the frame edge fall back
  to the box-area heuristic and are reported as "close" without a number.
- **Problems are spoken too:** model load failure, camera not found, camera
  disconnected / reconnected.

## Tuning without touching code

Edit `config/config.yaml` (unknown keys and bad values are rejected at
startup with a clear message):

- `interaction.mode`, `interaction.feedback_on_empty`, `interaction.console_keys`
- `model.confidence`, `model.imgsz` (320/416 = faster on slow CPUs), `model.infer_every_n_frames`, `model.device`
- `alerts.class_map` / `priority_map` / `cooldown_seconds` — which objects, how important, how often
- `alerts.object_heights_m`, `alerts.distance_thresholds_m`, `camera.vertical_fov_deg` — distance estimation
- `alerts.max_announcements`, `alerts.approach_ratio`
- `tts.language` (`en`, `hi`, `pa`), `tts.voice`, `tts.rate`, `tts.urgent_rate_boost`, `tts.earcons`, `tts.speak_distance`
- `logging.max_session_logs`, `logging.metrics_interval_sec`

### Calibrating distance

Stand someone of known height at a measured distance, fully in view, and run:

```bash
python scripts/calibrate_fov.py --distance 3.0 --height 1.72
```

Put the printed `vertical_fov_deg` in the config.

### Hindi / Punjabi voices

Phrases are built in English, Hindi and Punjabi. Speech in Hindi or Punjabi
needs a matching Windows voice: *Settings → Time & language → Speech → Add
voices* (Hindi: "Microsoft Kalpana/Hemant"). The installed voices are listed
in the session log; if none matches, the default voice is used and a warning
is logged. Set `tts.voice` to force a specific one.

### Adding stairs, doors, potholes… (custom classes)

COCO (YOLOv8n's training set) has no stairs/door/pothole/curb classes. To add
them, fine-tune on a YOLO-format dataset (e.g. from Roboflow Universe):

```bash
python scripts/train_custom.py --data path/to/data.yaml --epochs 50 --device 0
```

Then add `models/custom_hazards.pt` to `model.extra_weights` and map its
classes in `alerts.class_map` (e.g. `stairs: [stairs]`). Phrases for
stairs, door, pothole and curb already exist in all three languages. The app
warns at startup if `class_map` names a class no loaded model can detect.

## Metrics

Every session logs inference latency (median / p95) and loop fps every
`logging.metrics_interval_sec`, plus a summary on exit. The preview shows
current latency and fps. Reference numbers on the development laptop (CPU,
`imgsz: 640`): ~42 ms median, ~49 ms p95, ~21 frames/s.

## Tests

```bash
pytest
```

73 tests covering alert filtering, direction, distance and proximity,
tracking/approach detection, cooldown escalation, multi-alert selection,
config validation, phrases in all languages, the TTS queue (flush, urgency,
shutdown), key mapping, box parsing, frame conversion, log pruning and UI
rendering. No camera, model or audio device needed.

## Known limitations

- **Stairs, doors, potholes and curbs need custom weights** (see above) — no
  trained model ships with the project.
- **Distance is an estimate** from typical object heights, so it is off
  for unusually tall/short objects and before `calibrate_fov.py` has been run.
  Its accuracy hasn't been measured yet. A depth camera would give true depth.
- **"Pole" is approximated** via fire hydrant / stop sign / traffic light.
- **Approach detection needs consecutive scans** (continuous mode or quick
  repeated presses); a single press can't see motion.
- **Hindi/Punjabi speech** depends on a voice being installed in Windows.
- **pyttsx3 fallback** (non-Windows) cannot cut off a sentence mid-way;
  urgent messages wait for the current one to finish.
- **Not validated on Raspberry Pi/edge hardware** or with blind users in the field.

## Project layout

```
blind_assist/           application package
  main.py                entry point / session loop / metrics
  config_manager.py      typed config loading + strict validation
  camera_manager.py      webcam capture + reconnect
  preprocessing.py       frame validity check + format normalisation
  detection_engine.py    YOLO wrapper (base + extra weights)
  tracker.py             IoU tracker for approach detection
  alert_manager.py       filtering, direction, distance, priority, cooldown/escalation
  phrases.py             spoken phrases (en / hi / pa)
  tts_service.py         interruptible, non-blocking speech
  controls.py            keyboard / clicker / terminal input
  ui.py                  modern app window (feed + sidebar controls)
  logger.py              session logging + log pruning
config/config.yaml       runtime tuning
scripts/                 validation, benchmark, FOV calibration, custom training
tests/                   pytest suite (pure logic only)
```
