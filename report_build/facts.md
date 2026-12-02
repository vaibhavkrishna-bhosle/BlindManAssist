# Fact sheet - Smart Blind Assistance System (BlindManAssist)

## Purpose
Camera-driven desktop prototype that detects mobility-relevant objects with YOLOv8n and
announces them as short spoken directions, e.g. "person ahead, 2 meters",
"vehicle on the right, close, approaching". Runs offline after the weights file exists.

## Users
- Primary: blind / visually impaired person (audio output, keyboard / clicker / foot pedal input)
- Secondary: helper / developer / examiner (preview window, logs, config file, scripts)

## Pipeline
camera -> preprocessing -> YOLOv8n (+ optional extra weights) -> class filter ->
IoU tracking -> direction / distance / proximity -> priority -> cooldown + escalation ->
phrase composition (en/hi/pa) -> TTS worker thread (SAPI on Windows, pyttsx3 fallback)

## Modules (blind_assist/)
| File | Lines | Role |
|---|---|---|
| main.py | 384 | argparse entry, Session class (start/run/stop), Metrics dataclass, compose_announcement, _run_inference, metrics logging |
| config_manager.py | 282 | dataclasses CameraConfig, ModelConfig, AlertConfig, TTSConfig, LoggingConfig, InteractionConfig, AppConfig; _coerce, _build, _validate, resolve_path, load_config; ConfigError |
| camera_manager.py | 76 | CameraManager: open (CAP_DSHOW then default backend), read_frame, reconnect (reconnect_attempts x reconnect_delay_sec), release; warns if camera ignores requested resolution |
| preprocessing.py | 38 | is_valid_frame, to_bgr (gray/BGRA -> BGR uint8, contiguous), prepare_for_inference |
| detection_engine.py | 127 | Detection dataclass (center_x_norm, box_area_norm, box_height, touches_vertical_edge margin 3 px), parse_boxes (clamps), DetectionEngine (lazy ultralytics import, base + extra weights, warm_up, detect, last_latency_ms, class_names) |
| tracker.py | 109 | iou(); Track (history deque maxlen 30, growth_ratio); SimpleTracker (ttl 1.5 s, iou_threshold 0.2, approach_ratio 1.3, window 1.2 s, min_span 0.3 s, greedy best-IoU-first matching within same category) |
| alert_manager.py | 225 | Alert dataclass (urgent = near or approaching); AlertManager: filter_by_class, estimate_direction (center_band), estimate_distance (pinhole), _area_proximity, estimate_proximity, compute_priority, cooldown, _escalated, mark_announced, build_alerts, select_alerts, select_alert, unknown_class_names |
| phrases.py | 175 | PHRASES for en/hi/pa (11 categories, 3 directions, 14 system phrases), VOICE_HINTS, category_name, system_phrase, format_distance, build_phrase, build_scene_summary |
| tts_service.py | 263 | TTSService: queue maxsize 10, generation counter for flush, daemon worker thread; SAPI.SpVoice via win32com (comtypes fallback) with SVSF_ASYNC=1 and SVSF_PURGE_BEFORE_SPEAK=2; pyttsx3 fallback; sapi_rate(wpm) = clamp(round((wpm-175)/15), -10, 10); earcon winsound.Beep(1200 Hz, 90 ms) |
| controls.py | 113 | command constants scan/describe/toggle_mode/help/quit; _CHAR_COMMANDS; _WIN_EXT_KEYS (PageDown 0x220000, Right 0x270000 -> scan; PageUp 0x210000, Left 0x250000 -> describe); ConsoleInput thread (msvcrt on Windows, line mode on POSIX) |
| ui.py | 146 | UIState, UIOverlay: guide lines for LEFT/AHEAD/RIGHT, boxes (red = announced, amber = other) kept 3 s, status banner, latency/fps text, bottom button (button rect width min(460, 0.8w), height 44) |
| logger.py | 63 | prune_old_logs, setup_logger (logs/session_YYYYmmdd_HHMMSS.log, file + console), get_logger |

## Scripts
- validate_camera.py: opens camera, reads frame, loads model, runs inference
- validate_tts.py: speaks normal, urgent, system phrase, then interrupts a long help phrase
- benchmark.py: N frames from webcam or video; model median latency, pipeline median/p95/max, throughput, categories seen
- calibrate_fov.py: fov = 2*atan((H/2)/focal), focal = box_h*distance/real_h; median of 15 samples, 30 s timeout
- train_custom.py: fine-tunes yolov8n.pt on a YOLO data.yaml, copies best.pt to models/custom_<name>.pt

## Configuration (config/config.yaml) - key values
camera: device_index 0, 640x480, reconnect_attempts 5, reconnect_delay_sec 1.0, vertical_fov_deg 48.0
model: models/yolov8n.pt, extra_weights [], confidence 0.45, iou 0.5, device cpu, imgsz 640, infer_every_n_frames 1
alerts.class_map: person[person], chair[chair], table[dining table], bicycle[bicycle],
  vehicle[car, motorcycle, bus, truck, train], bag[backpack, handbag, suitcase], pole[fire hydrant, stop sign, traffic light]
priority_map: vehicle 100, bicycle 80, person 70, pole 60, chair 40, table 40, bag 30 (unknown -> 10)
bonuses: near +30, medium +15, center +10, approaching +25
cooldown_seconds: vehicle 3, bicycle 3, person 4, pole 4, chair 5, table 5, bag 5; default 4
center_band 0.34; proximity_thresholds near 0.18 / medium 0.06 (box area fraction)
object_heights_m: person 1.7, chair 0.9, table 0.75, bicycle 1.0, vehicle 1.5, bus 3.0, truck 3.0, train 3.8, motorcycle 1.3, bag 0.5 (pole: none)
distance_thresholds_m near 1.5 / medium 3.5; max_announcements 2; approach_ratio 1.3; track_ttl_sec 1.5
tts: engine auto, rate 175, volume 1.0, language en, voice "", urgent_rate_boost 30, earcons true, speak_distance true
logging: logs, INFO, console true, max_session_logs 20, metrics_interval_sec 30
interaction: mode button, feedback_on_empty true, console_keys true

## Algorithms
- Direction: cx_norm < 0.5 - band/2 -> left; > 0.5 + band/2 -> right; else center (band 0.34 -> [0.33, 0.67])
- Distance: focal_px = (H/2)/tan(vfov/2); d = real_h * focal_px / box_h_px; None if no height or box touches top/bottom edge (3 px)
- Proximity: distance thresholds if distance known, else area fraction thresholds
- Priority = base + proximity bonus + center bonus + approach bonus
- Tracker: greedy IoU >= 0.2, same category; approaching if area ratio over 1.2 s window >= 1.3 and span >= 0.3 s
- Cooldown keyed by (category, direction); bypassed on manual press; overridden if proximity rank rises or approaching turns true
- Continuous mode: non-urgent alerts dropped if TTS busy; urgent flushes and interrupts
- Distance speech: >=3 m whole metres, below in 0.5 m steps, min 0.5

## Data
No dataset is shipped. Model: COCO-pretrained yolov8n.pt (6,549,796 bytes, 80 classes). Input: live webcam frames.
Outputs: speech, preview overlay, session logs (logs/session_*.log). Two logs present (2026-09-30, 2026-11-10).
Log 2026-11-10: SAPI voices David and Zira; model loaded in 3.3 s; camera ignored 640x480 and delivered 1280x720; continuous mode.

## Technologies (requirements.txt)
opencv-python 5.0.0.93, ultralytics 8.3.253, torch 2.15.0, torchvision 0.29.2, numpy 2.5.4, pyttsx3 2.99, PyYAML 6.0.3, pywin32 312 (win32), pytest 9.2.0 (dev). Python 3.14 on Windows 11.

## Mismatches / limitations noticed
- README says reference latency ~42 ms median / ~49 ms p95 / ~21 fps; measured values in report come from our run only.
- README states 73 tests; measured count recorded below.
- Session.__init__ sets _frame_size from config (640x480) until the first frame arrives; camera may deliver 1280x720.
- main._log_metrics_if_due uses upper median window[len//2] and p95 index min(len-1, int(len*0.95)); benchmark.py uses s[int(len*0.95)-1] - slightly different p95 definitions.
- pole category has no object height so never gets a numeric distance.
- No stairs/door/pothole/curb weights shipped; phrases exist.
- Old log (2026-09-30) shows "Ready. Press the button to scan" whereas phrases.py now says "Ready. Press space to scan" (code changed since).
- Approach detection needs consecutive inferences.
- pyttsx3 fallback cannot interrupt mid-sentence.

## Folder tree
(see report Chapter 8)

## Measured results
(filled in after runs - see measurements.md)
