# -*- coding: utf-8 -*-
"""Chapters 6-10 and the Conclusion."""

from chapters_1_5 import DIAGRAM_STYLE

VENV_SIZE = "1.3 GB"

BODY_B = [
    # =====================================================================
    ("chapter", 6, "REQUIREMENT ANALYSIS"),
    ("h2", "6.1 System Requirement Specification"),
    ("h3", "6.1.1 General Description"),
    ("p", "The system is a single-user desktop application for Windows. The primary user is a blind or visually "
          "impaired person who hears the output and issues commands with keys, a presentation clicker or a foot "
          "pedal. The secondary user is a sighted helper who installs the software, positions the camera, edits "
          "`config/config.yaml`, runs the validation and calibration scripts and reads the session logs. The "
          "system has no network, database or server component."),
    ("h3", "6.1.2 System Objectives"),
    ("bullets", [
        "Announce the most important nearby obstacles within a fraction of a second of a request.",
        "Keep speech short and non-repetitive, but never suppress a warning that has become more urgent.",
        "Remain usable without sight: every state change and failure is spoken.",
        "Be adjustable without programming, and fail with a clear message rather than crash.",
    ]),
    ("h3", "6.1.3 Functional Requirements"),
    ("numbered", [
        "**FR1 Capture:** open the configured camera, read frames, and reconnect up to `reconnect_attempts` times "
        "with `reconnect_delay_sec` between tries, announcing loss and recovery.",
        "**FR2 Detect:** run YOLOv8n (and any extra weights) with the configured confidence, IoU, device and input "
        "size, and merge detections from all models.",
        "**FR3 Filter:** keep only detections whose class appears in `alerts.class_map`.",
        "**FR4 Localise:** classify each relevant object as left, center or right, estimate distance where "
        "possible, and assign near, medium or far.",
        "**FR5 Track:** link objects across inferences and mark those whose box grows by `approach_ratio` within "
        "1.2 s as approaching.",
        "**FR6 Select:** rank by priority and choose up to `max_announcements` alerts, one per category and "
        "direction, honouring cooldown except on manual request or escalation.",
        "**FR7 Speak:** compose phrases in the configured language and speak them without blocking; urgent "
        "phrases interrupt, are faster and are preceded by a beep.",
        "**FR8 Describe:** on request, summarise every relevant object grouped by category and direction.",
        "**FR9 Control:** accept scan, describe, toggle mode, help and quit from the preview window, mouse and "
        "terminal, including PageDown and PageUp from a clicker.",
        "**FR10 Configure:** load and validate all parameters from YAML, rejecting unknown keys and bad values.",
        "**FR11 Log:** write a per-session log with metrics and a summary, and prune old logs.",
    ]),
    ("h3", "6.1.4 Non-Functional Requirements"),
    ("bullets", [
        "**Performance:** median detector time under 100 ms per frame on the target CPU at the default input size.",
        "**Responsiveness:** speech must never stall frame capture or detection.",
        "**Reliability:** an error in one frame must not end the session; errors are counted and logged.",
        "**Usability:** a full set of controls reachable with five keys and a two-button clicker.",
        "**Privacy:** no images stored or transmitted.",
        "**Maintainability:** decision logic separated from hardware so that it can be tested automatically.",
        "**Portability:** pyttsx3 fallback and line-based console input for non-Windows systems.",
    ]),

    ("h2", "6.2 Software Specifications"),
    ("p", "Table 11 lists the software environment in which the system was built and measured."),
    ("table", "Software specifications",
     ["Item", "Specification"],
     [
         ["Operating system", "Windows 11 (SAPI voice and DirectShow camera back-end)"],
         ["Language and runtime", "Python 3.14.4 (README requires 3.10 or later)"],
         ["Libraries", "opencv-python 5.0.0.93, ultralytics 8.3.253, torch 2.15.0 (CPU), torchvision 0.29.2, numpy 2.5.4, PyYAML 6.0.3, pyttsx3 2.99, pywin32 312"],
         ["Test tools", "pytest 9.2.0"],
         ["Model", "YOLOv8n COCO weights, models/yolov8n.pt"],
         ["Voices found on the test machine", "Microsoft David Desktop and Microsoft Zira Desktop (English, United States)"],
         ["Editor", "Any Python editor; configuration is plain YAML"],
     ], [4.6, 11.8]),

    ("h2", "6.3 Hardware Specifications"),
    ("p", "Table 12 gives the hardware used for development and measurement, alongside the minimum the software "
          "itself requires."),
    ("table", "Hardware specifications",
     ["Component", "Used for measurement", "Required by the software"],
     [
         ["Processor", "AMD Ryzen 9 5900HS, 16 logical processors", "x86-64 CPU able to run PyTorch; a CUDA GPU is optional"],
         ["Memory", "About 39 GB reported by Windows", "Not measured; enough for PyTorch and OpenCV"],
         ["Storage", f"Isolated Python environment occupied {VENV_SIZE}", f"About {VENV_SIZE} for libraries plus 6.5 MB for the model"],
         ["Camera", "Built-in webcam (team's session log shows 1280 × 720 delivered)", "Any USB or built-in webcam"],
         ["Audio", "Laptop speakers", "Speakers or earphones"],
         ["Input", "Laptop keyboard", "Keyboard; optionally a USB or Bluetooth presentation clicker or foot pedal"],
     ], [3.0, 6.6, 6.8]),

    ("h2", "6.4 Use Case Description"),
    ("p", "Table 13 describes the main use cases, the actor who starts each one and the system's response."),
    ("table", "Use case descriptions",
     ["ID", "Use case", "Actor", "Trigger", "System response"],
     [
         ["UC1", "Start system", "Helper or user", "python -m blind_assist.main", "Validates config, loads model, opens camera, speaks “Ready. Press space to scan” or “Ready. Scanning”"],
         ["UC2", "Scan now", "User", "Space, Enter, C, R, PageDown, Right arrow or button click", "Detects, speaks up to two hazards or “No obstacles detected”"],
         ["UC3", "Describe scene", "User", "D, PageUp or Left arrow", "Speaks all relevant objects grouped, e.g. “2 people ahead, chair on the left”"],
         ["UC4", "Toggle mode", "User", "M or B", "Switches button and continuous mode, resets tracker, speaks the new mode"],
         ["UC5", "Hear help", "User", "H or ?", "Speaks the list of controls"],
         ["UC6", "Receive continuous warnings", "User", "Continuous mode active", "Announces new or escalated hazards automatically"],
         ["UC7", "Quit", "User", "Q, Esc or Ctrl+C", "Releases camera, logs summary, speaks “Shutting down”"],
         ["UC8", "Tune behaviour", "Helper", "Edit config.yaml", "New values applied at next start, or a clear error"],
         ["UC9", "Calibrate distance", "Helper", "scripts/calibrate_fov.py", "Prints vertical_fov_deg to put in the config"],
     ], [1.2, 2.8, 2.2, 4.4, 5.8]),

    ("h2", "6.5 Constraints and Assumptions"),
    ("bullets", [
        "The camera faces forward at roughly chest height, so left and right in the image match the user's left "
        "and right.",
        "Objects have roughly their typical height; distance is otherwise biased.",
        "The vertical field of view is 48° unless calibrated.",
        "Recognition is limited to the COCO classes mapped in the configuration.",
        "Interruptible speech requires Windows SAPI; Hindi or Punjabi speech requires a matching installed voice.",
        "With `--no-preview`, the terminal window must have keyboard focus for key presses to be received.",
        "Approach detection needs at least two inferences at least 0.3 s apart.",
    ]),

    ("h2", "6.6 Performance Criteria"),
    ("p", "Table 14 sets out the performance criteria the team adopted for the prototype and the values actually "
          "measured, which are discussed in Chapter 10."),
    ("table", "Performance criteria and measured values",
     ["Criterion", "Target adopted", "Measured"],
     [
         ["Median detector time, imgsz 640", "≤ 100 ms", "45.6 ms (bus.jpg), 39.3 ms (zidane.jpg)"],
         ["End-to-end throughput, imgsz 640", "≥ 10 frames/s", "21.1 frames/s (benchmark.py, 100 frames)"],
         ["Model load time", "≤ 10 s", "1.92 s to 5.4 s across runs"],
         ["Alert manager overhead", "≤ 1 ms per inference", "26.3 µs for four detections"],
         ["Automated tests passing", "100%", "73 of 73"],
         ["Approach flagged for a fast-growing object", "Within the 1.2 s window", "Flagged at 0.8 s, area ratio 1.49"],
         ["Distance error", "To be defined", "________ (to be filled after a calibrated distance trial)"],
     ], [5.6, 4.0, 6.8]),

    # =====================================================================
    ("chapter", 7, "DESIGN"),
    ("p", "The design separates hardware-facing modules (camera, model, speech, input, preview) from pure decision "
          "modules (configuration, alert manager, tracker, phrases). The pure modules import nothing that needs a "
          "camera, model or speaker, which is what makes them testable. This chapter presents the data flow, "
          "architecture, interactions and the main algorithms."),

    ("h2", "7.1 Data Flow Diagram"),
    ("p", "Figure 7.1 is the context-level data flow diagram, showing the system as one process with its external "
          "entities. Figure 7.2 expands it into the main internal processes and data stores."),
    ("figure", "diagram", "Image generation prompt",
     "Level-0 data flow diagram. Centre circle labelled '0 Smart Blind Assistance System'. External entity "
     "rectangles: left 'Webcam' with arrow into the circle labelled 'video frames'; top-left 'Visually impaired "
     "user' with arrow into the circle labelled 'scan / describe / mode / help / quit'; right 'Speaker or earphones' "
     "with arrow out of the circle labelled 'spoken warnings'; top-right 'Helper' with arrow into the circle "
     "labelled 'config.yaml settings'; bottom open-ended rectangle data store 'Session logs' with arrow out of "
     "the circle labelled 'log records'; bottom-left data store 'yolov8n.pt' with arrow into the circle labelled "
     "'model weights'. " + DIAGRAM_STYLE,
     "Context-level (level 0) data flow diagram"),
    ("figure", "diagram", "Image generation prompt",
     "Level-1 data flow diagram, left to right. Processes as circles: '1.0 Capture and validate frame', '2.0 "
     "Detect objects', '3.0 Filter and track', '4.0 Localise and rank', '5.0 Select with cooldown', '6.0 Compose "
     "phrase', '7.0 Speak'. Arrows: 'Webcam' -> 1.0 'raw frame'; 1.0 -> 2.0 'BGR frame'; data store 'D1 yolov8n.pt' "
     "-> 2.0 'weights'; 2.0 -> 3.0 'detections'; data store 'D2 config.yaml' -> 3.0, 4.0, 5.0 'class map, thresholds, "
     "priorities, cooldowns'; 3.0 -> 4.0 'relevant detections + tracks'; 4.0 -> 5.0 'ranked alerts'; data store 'D3 "
     "last-announced table' <-> 5.0 'time, proximity, approaching'; 5.0 -> 6.0 'chosen alerts'; 6.0 -> 7.0 'phrase'; "
     "7.0 -> 'Speaker'. External entity 'User' -> 5.0 'scan (bypass cooldown)'. Every process -> data store 'D4 "
     "session log'. " + DIAGRAM_STYLE,
     "Level 1 data flow diagram"),

    ("h2", "7.2 System Architecture and Algorithm"),
    ("p", "Figure 7.3 shows the layered architecture. The `Session` class in `main.py` owns one instance of each "
          "service and runs the loop on the main thread. Speech runs on a separate daemon thread (`tts-worker`) and "
          "terminal input on another (`console-input`), communicating through thread-safe queues."),
    ("figure", "diagram", "Image generation prompt",
     "Three horizontal layers stacked top to bottom. Top layer 'Interface layer' containing boxes 'Preview window "
     "(ui.py UIOverlay)', 'Keyboard / clicker / mouse (controls.py)', 'Speech output (tts_service.py, thread "
     "tts-worker)'. Middle layer 'Control layer' containing one wide box 'Session loop (main.py): start, run, stop, "
     "metrics'. Bottom layer split into two groups: 'Hardware services' with boxes 'CameraManager', "
     "'DetectionEngine (YOLOv8n)', 'Logger'; and 'Pure decision logic' with boxes 'AppConfig (config_manager.py)', "
     "'AlertManager', 'SimpleTracker', 'Phrases (en/hi/pa)'. Arrows from the Session box down to every bottom box "
     "and up to every top box. Label the arrow to the speech box 'queue (max 10)'. Label the arrow from the "
     "controls box 'command queue'. " + DIAGRAM_STYLE,
     "Layered system architecture"),
    ("p", "The central algorithm is the alert selection performed for every inference. Its steps are:"),
    ("numbered", [
        "Map each detection's class name to a category through `class_map`; drop unmapped detections.",
        "Remove tracks not seen for more than 1.5 s; match detections to remaining tracks of the same category by "
        "greedy best-IoU-first pairing with IoU ≥ 0.2; start new tracks for the rest; append (time, box area) to "
        "each track's history.",
        "Direction: left if the box centre is below 0.33 of the frame width, right if above 0.67, otherwise center.",
        "Distance: D = H·f/h if the category or class has a typical height and the box is at least 3 px away from "
        "the top and bottom edges; otherwise none.",
        "Proximity: near if D ≤ 1.5 m, medium if D ≤ 3.5 m, else far; without D, near if box area ≥ 18% of the frame, "
        "medium if ≥ 6%, else far.",
        "Approaching: the ratio of the newest to the oldest box area within the last 1.2 s is ≥ 1.3, with at least "
        "0.3 s between them.",
        "Priority = base + (30 near, 15 medium) + (10 if center) + (25 if approaching); sort descending.",
        "Walk the sorted list, skip a second alert for the same category and direction, skip alerts in cooldown "
        "unless the request was manual or the hazard escalated, and stop after two.",
    ]),

    ("h2", "7.3 Sequence Diagram"),
    ("p", "Figure 7.4 traces a button press in button mode from the key press to the spoken sentence."),
    ("figure", "diagram", "Image generation prompt",
     "UML sequence diagram with lifelines left to right: 'User', 'controls / preview window', 'Session (main.py)', "
     "'CameraManager', 'DetectionEngine', 'AlertManager', 'SimpleTracker', 'Phrases', 'TTSService worker'. "
     "Messages in order: 1 User -> controls 'press Space'; 2 controls -> Session 'SCAN command'; 3 Session -> "
     "CameraManager 'read_frame()'; 4 CameraManager -> Session 'frame'; 5 Session -> DetectionEngine 'detect(frame)'; "
     "6 DetectionEngine -> Session 'detections, latency'; 7 Session -> AlertManager 'filter_by_class()'; 8 Session -> "
     "AlertManager 'select_alerts(bypass_cooldown=True)'; 9 AlertManager -> SimpleTracker 'update(items, now)'; 10 "
     "SimpleTracker -> AlertManager 'tracks'; 11 AlertManager -> Session 'up to 2 alerts'; 12 Session -> Phrases "
     "'compose_announcement()'; 13 Phrases -> Session 'phrase text'; 14 Session -> TTSService 'speak(phrase, "
     "flush=True, urgent)'; 15 Session -> AlertManager 'mark_announced()'; 16 TTSService -> User 'audio'. Show "
     "message 14 as asynchronous (open arrowhead). " + DIAGRAM_STYLE,
     "Sequence diagram for an on-demand scan"),

    ("h2", "7.4 Use Case Diagram"),
    ("p", "Figure 7.5 shows the actors and the use cases listed in Table 13."),
    ("figure", "diagram", "Image generation prompt",
     "UML use case diagram. System boundary rectangle titled 'Smart Blind Assistance System'. Actor stick figure "
     "on the left 'Visually impaired user' connected to ovals 'Start system', 'Scan now', 'Describe scene', "
     "'Toggle mode', 'Hear help', 'Receive continuous warnings', 'Quit'. Actor stick figure on the right 'Helper' "
     "connected to ovals 'Start system', 'Tune behaviour (config.yaml)', 'Calibrate distance', 'Validate camera and "
     "speech', 'Read session logs'. Oval 'Scan now' has an <<include>> arrow to oval 'Select and speak alerts'; "
     "'Receive continuous warnings' has an <<include>> arrow to the same oval. " + DIAGRAM_STYLE,
     "Use case diagram"),

    ("h2", "7.5 Activity Flow"),
    ("p", "Figure 7.6 shows the activity flow of one loop iteration, covering both modes."),
    ("figure", "diagram", "Image generation prompt",
     "UML activity diagram, top to bottom. Start node -> 'Read frame' -> decision 'Frame valid?'. No branch -> "
     "'Speak: Camera disconnected' -> 'Reconnect (5 tries, 1 s apart)' -> decision 'Reconnected?' (Yes -> 'Speak: "
     "Camera reconnected' -> back to 'Read frame'; No -> 'Speak: Camera not available' -> end node). Yes branch "
     "of 'Frame valid?' -> 'Collect commands' -> decision 'Quit?' (Yes -> end node). No -> decision 'Scan, describe, "
     "or continuous and Nth frame?' (No -> 'Draw preview' -> back to 'Read frame'). Yes -> 'Detect objects' -> "
     "decision 'Describe?' (Yes -> 'Speak scene summary' -> 'Draw preview'). No -> 'Select up to 2 alerts' -> "
     "decision 'Any alert?' (No and manual -> 'Speak: No obstacles detected'; No and continuous -> 'Draw "
     "preview'). Yes -> decision 'Continuous, not urgent and speech busy?' (Yes -> drop -> 'Draw preview'; No -> "
     "'Speak phrase (urgent: beep, faster, interrupt)' -> 'Mark announced' -> 'Draw preview'). " + DIAGRAM_STYLE,
     "Activity flow of the session loop"),

    ("h2", "7.6 Module Hierarchy"),
    ("p", "Table 15 lists the modules of the `blind_assist` package with their main classes and functions and "
          "their dependencies."),
    ("table", "Module hierarchy of the blind_assist package",
     ["Module", "Lines", "Main classes and functions", "Depends on"],
     [
         ["main.py", "384", "Session, Metrics, compose_announcement, run, main", "all modules below"],
         ["config_manager.py", "282", "AppConfig and six section dataclasses, load_config, ConfigError", "PyYAML"],
         ["alert_manager.py", "225", "Alert, AlertManager", "config_manager, detection_engine, tracker"],
         ["tts_service.py", "263", "TTSService, sapi_rate", "phrases, pywin32 or pyttsx3"],
         ["phrases.py", "175", "PHRASES, build_phrase, build_scene_summary, format_distance", "none"],
         ["ui.py", "146", "UIOverlay, UIState", "OpenCV, alert_manager"],
         ["detection_engine.py", "127", "Detection, DetectionEngine, parse_boxes", "ultralytics (lazy import)"],
         ["controls.py", "113", "ConsoleInput, command_for_char, command_for_cv_key", "msvcrt"],
         ["tracker.py", "109", "SimpleTracker, Track, iou", "detection_engine"],
         ["camera_manager.py", "76", "CameraManager", "OpenCV"],
         ["logger.py", "63", "setup_logger, prune_old_logs, get_logger", "logging"],
         ["preprocessing.py", "38", "is_valid_frame, to_bgr, prepare_for_inference", "NumPy, OpenCV"],
     ], [3.6, 1.4, 6.4, 5.0]),

    ("h2", "7.7 Pseudocode"),
    ("p", "The session loop of `Session.run` and the selection in `AlertManager.select_alerts` are given below in "
          "pseudocode."),
    ("code", "Pseudocode 7.1: Session loop (main.py)",
     "procedure RUN_SESSION\n"
     "    frame_count <- 0\n"
     "    loop\n"
     "        frame <- READ_FRAME()            // reconnects; raises CameraGone on failure\n"
     "        if frame is None then continue\n"
     "        frame_count <- frame_count + 1\n"
     "        update fps (exponential moving average, factor 0.9)\n"
     "        scan, describe <- false\n"
     "        for cmd in COLLECT_COMMANDS() do\n"
     "            if cmd = QUIT then return 0\n"
     "            if cmd = TOGGLE_MODE then switch mode, reset tracker, speak mode\n"
     "            if cmd = HELP then speak help\n"
     "            if cmd = SCAN then scan <- true\n"
     "            if cmd = DESCRIBE then describe <- true\n"
     "        auto <- (mode = continuous) and (frame_count mod N = 0)\n"
     "        if scan or describe or auto then\n"
     "            try RUN_INFERENCE(frame, manual = scan or describe, describe)\n"
     "            on error: errors <- errors + 1; if manual then speak \"Detection error\"\n"
     "        log metrics if 30 s have passed\n"
     "        if preview then draw overlay, read key, stop if window closed\n"
     "    end loop"),
    ("code", "Pseudocode 7.2: Alert selection (alert_manager.py)",
     "function SELECT_ALERTS(detections, bypass_cooldown, limit = 2)\n"
     "    candidates <- BUILD_ALERTS(detections)   // track, localise, rank; sorted by priority\n"
     "    chosen <- [], seen <- {}\n"
     "    for alert in candidates do\n"
     "        key <- (alert.category, alert.direction)\n"
     "        if key in seen then continue\n"
     "        seen <- seen + {key}\n"
     "        if not bypass_cooldown and IN_COOLDOWN(key) and not ESCALATED(alert) then continue\n"
     "        append alert to chosen\n"
     "        if size(chosen) >= limit then break\n"
     "    return chosen\n"
     "\n"
     "function ESCALATED(alert)\n"
     "    last <- last_announced[(alert.category, alert.direction)]\n"
     "    return last is None or rank(alert.proximity) > last.rank\n"
     "           or (alert.approaching and not last.approaching)"),

    ("h2", "7.8 Output Design"),
    ("p", "The system has no database; its outputs are spoken phrases and log records. Table 16 defines the "
          "structure of each phrase element and gives the English, Hindi and Punjabi forms taken from "
          "`phrases.py`."),
    ("table", "Design of the spoken phrase",
     ["Element", "Rule", "English", "Hindi", "Punjabi"],
     [
         ["Category", "Category name", "vehicle", "वाहन", "ਵਾਹਨ"],
         ["Direction", "center / left / right", "ahead / on the left / on the right", "सामने / बाईं ओर / दाईं ओर", "ਸਾਹਮਣੇ / ਖੱਬੇ ਪਾਸੇ / ਸੱਜੇ ਪਾਸੇ"],
         ["Distance", "Whole metres from 3 m; 0.5 m steps below; minimum 0.5", "2.5 meters", "2.5 मीटर", "2.5 ਮੀਟਰ"],
         ["Near qualifier", "Added when proximity is near", "close", "पास में", "ਨੇੜੇ"],
         ["Approach qualifier", "Added when approaching", "approaching", "पास आ रहा है", "ਨੇੜੇ ਆ ਰਿਹਾ ਹੈ"],
         ["Separator", "Parts joined by commas; alerts joined by full stops", "“vehicle on the right, 1 meter, close, approaching. person ahead, 3 meters”", "–", "–"],
     ], [2.6, 4.2, 3.6, 3.0, 3.0]),
    ("p", "Each log record has the form `timestamp LEVEL logger: message`. The key messages are “Selected alert”, "
          "“Spoke (SAPI)”, “Metrics: n inferences in last window, median m ms, p95 p ms, loop f fps” and “Session "
          "summary: n inferences, avg m ms, max x ms, a announcements, e errors”."),

    # =====================================================================
    ("chapter", 8, "IMPLEMENTATION"),
    ("h2", "8.1 Implementation Overview"),
    ("p", "The system is implemented in Python as the package `blind_assist` (twelve modules, 2,001 lines), five "
          "scripts (313 lines), eleven test files (761 lines) and a 112-line configuration file. It is started "
          "with `python -m blind_assist.main`, optionally with `--continuous`, `--mode`, `--no-preview`, "
          "`--language` and `--config`. Paths in the configuration are resolved against the project folder, so "
          "the program can be launched from any directory."),

    ("h2", "8.2 Module-wise Implementation"),
    ("h3", "8.2.1 Configuration Manager (config_manager.py)"),
    ("p", "Six dataclasses hold the sections of the configuration, with defaults matching the shipped file. "
          "`_build` rejects unknown keys and lists the valid ones; `_coerce` checks each value against the type of "
          "its default, treating booleans separately so that `'no'` is not accepted as false. `_validate` checks "
          "ranges and cross-references: confidence and IoU in (0, 1], `imgsz` a multiple of 32, near thresholds "
          "on the correct side of medium, and every key in `priority_map` and `cooldown_seconds` present in "
          "`class_map`. Every problem becomes a `ConfigError`, which `main.run` prints before exiting with code 1."),
    ("h3", "8.2.2 Camera Manager (camera_manager.py)"),
    ("p", "`open` tries the DirectShow back-end first because it opens Windows webcams quickly, then falls back to "
          "OpenCV's default. It requests the configured resolution and logs a warning if the camera delivers a "
          "different one, as happened in the team's session of 10 November 2026 (1280 × 720 instead of 640 × 480). "
          "`reconnect` releases the device and retries `reconnect_attempts` times."),
    ("h3", "8.2.3 Preprocessing (preprocessing.py)"),
    ("p", "Because Ultralytics performs its own resizing and normalisation, this module only checks that a frame "
          "is a non-empty array with 1, 3 or 4 channels and converts grey-scale or BGRA frames to contiguous "
          "3-channel BGR uint8."),
    ("h3", "8.2.4 Detection Engine (detection_engine.py)"),
    ("p", "The `Detection` dataclass stores a box with its frame size and exposes the derived values used "
          "elsewhere. `DetectionEngine` imports Ultralytics only inside its constructor, so the rest of the "
          "package and the tests work without PyTorch. It loads the base weights and every file in "
          "`extra_weights`, runs each model on the frame and concatenates the results, recording the total time "
          "in `last_latency_ms`. `warm_up` runs one inference on a black image so that the first real request is "
          "not slowed by initialisation. `parse_boxes` is a separate function so that it can be tested with fake "
          "box objects."),
    ("h3", "8.2.5 Tracker (tracker.py)"),
    ("p", "`SimpleTracker.update` removes stale tracks, scores every pairing of a detection with a same-category "
          "track by IoU, and assigns pairs greedily from the highest score down so that each detection and track "
          "is used once. Each track keeps up to 30 (time, area) samples. `Track.growth_ratio` compares the newest "
          "sample with the oldest one inside the 1.2 s window and returns nothing if fewer than two samples exist "
          "or they are less than 0.3 s apart, which prevents a single noisy frame from triggering a warning."),
    ("h3", "8.2.6 Alert Manager (alert_manager.py)"),
    ("p", "This module implements the selection algorithm of Section 7.2. It stores, for each (category, "
          "direction) key, the time, proximity rank and approach state of the last announcement. "
          "`unknown_class_names` compares the class names in the configuration with those of the loaded models; "
          "with the shipped configuration and `yolov8n.pt` it returns an empty list, so all 16 mapped COCO names "
          "are valid. The constructor accepts a `time_fn` argument so that tests can control the clock."),
    ("h3", "8.2.7 Phrases (phrases.py)"),
    ("p", "A nested dictionary holds, for each language, the names of 11 categories (including stairs, door, "
          "pothole and curb for future custom models), three directions, qualifiers and 14 system messages. "
          "`build_phrase` assembles an alert phrase; `build_scene_summary` counts objects per category and "
          "direction, orders groups ahead, left, right, and pluralises English names (“2 people”, “2 buses”). "
          "Unknown languages fall back to English."),
    ("h3", "8.2.8 Text-to-Speech Service (tts_service.py)"),
    ("p", "The service starts a daemon thread that creates the speech engine, since COM objects must be used from "
          "the thread that created them. `speak` puts an utterance into a queue of size 10, dropping the oldest "
          "if full. A flush increments a generation counter and empties the queue; the worker skips utterances "
          "from an older generation and, while SAPI is speaking, polls every 50 ms and purges the current "
          "sentence if a newer generation appears. SAPI's rate scale of −10 to +10 is derived from words per "
          "minute by `sapi_rate`, so 175 maps to 0 and the urgent rate of 205 maps to +2. Urgent utterances are "
          "preceded by a 1200 Hz, 90 ms beep."),
    ("h3", "8.2.9 Controls (controls.py)"),
    ("p", "Character keys and Windows extended key codes from `cv2.waitKeyEx` are mapped to five commands. "
          "PageDown (0x220000) and Right arrow scan; PageUp (0x210000) and Left arrow describe, which is what lets "
          "a presentation clicker act as a two-button remote. `ConsoleInput` reads keys on a background thread "
          "with `msvcrt` on Windows, translating the two-byte codes of extended keys and Ctrl+C."),
    ("h3", "8.2.10 Preview Overlay (ui.py)"),
    ("p", "`UIOverlay.draw` copies the frame and adds guide lines marking the left, ahead and right zones, the "
          "boxes of relevant objects for 3 seconds (red for announced objects with distance and APPROACHING "
          "labels, amber for the rest), a translucent status banner with the mode badge, the latest latency and "
          "fps, and a clickable button at the bottom whose colour reflects idle, hover, triggered or continuous "
          "state."),
    ("h3", "8.2.11 Logger and Entry Point (logger.py, main.py)"),
    ("p", "`setup_logger` deletes the oldest session logs beyond the limit, creates a new timestamped file and "
          "optionally mirrors records to the console. `main.py` parses arguments, builds the `Session` and "
          "guarantees `stop` runs in a `finally` block. The `Metrics` dataclass accumulates inference count, "
          "average and maximum latency, announcements and errors, and a window of latencies for the periodic "
          "median and 95th-percentile report."),
    ("h3", "8.2.12 Utility Scripts (scripts/)"),
    ("p", "`validate_camera.py` and `validate_tts.py` check the camera with the model and the speech engine in "
          "isolation, the latter including an interruption test. `benchmark.py` measures model and pipeline "
          "latency and throughput on the webcam or a video file. `calibrate_fov.py` inverts the pinhole relation, "
          "computing the field of view from the median of 15 detections of an object of known height at a known "
          "distance. `train_custom.py` fine-tunes YOLOv8n on a YOLO-format dataset and copies the best weights to "
          "`models/`."),

    ("h2", "8.3 Project Folder Structure"),
    ("p", "The project folder is organised as follows (virtual environments and caches omitted)."),
    ("code", "Folder tree of the project",
     "BlindManAssist/\n"
     "|-- README.md\n"
     "|-- requirements.txt            pinned runtime libraries\n"
     "|-- requirements-dev.txt        adds pytest\n"
     "|-- blind_assist/\n"
     "|   |-- __init__.py\n"
     "|   |-- main.py                 entry point, Session loop, metrics\n"
     "|   |-- config_manager.py       typed config loading and validation\n"
     "|   |-- camera_manager.py       webcam capture and reconnect\n"
     "|   |-- preprocessing.py        frame check and format conversion\n"
     "|   |-- detection_engine.py     YOLO wrapper, Detection record\n"
     "|   |-- tracker.py              IoU tracker, approach detection\n"
     "|   |-- alert_manager.py        direction, distance, priority, cooldown\n"
     "|   |-- phrases.py              en / hi / pa phrase tables\n"
     "|   |-- tts_service.py          interruptible speech worker\n"
     "|   |-- controls.py             keys, clicker, terminal input\n"
     "|   |-- ui.py                   preview overlay\n"
     "|   `-- logger.py               session logs and pruning\n"
     "|-- config/\n"
     "|   `-- config.yaml             all runtime parameters\n"
     "|-- models/\n"
     "|   `-- yolov8n.pt              COCO-pretrained weights\n"
     "|-- logs/                       session_YYYYMMDD_HHMMSS.log files\n"
     "|-- scripts/\n"
     "|   |-- validate_camera.py\n"
     "|   |-- validate_tts.py\n"
     "|   |-- benchmark.py\n"
     "|   |-- calibrate_fov.py\n"
     "|   `-- train_custom.py\n"
     "`-- tests/                      11 test files, 73 tests\n"),

    ("h2", "8.4 Integration Environment"),
    ("p", "Integration was carried out on Windows 11 with Python 3.14.4 in a virtual environment created from "
          "`requirements-dev.txt`. The pure modules were integrated first under pytest; the hardware modules were "
          "then checked individually with `validate_camera.py` and `validate_tts.py`, and finally joined in "
          "`main.py`. For this report the team rebuilt the environment from the pinned requirements in a fresh "
          "folder (`report_build/venv`), confirming that the pins install together and that PyTorch resolves to the "
          "CPU build 2.15.0+cpu."),

    ("h2", "8.5 Implementation Outcome"),
    ("p", "The finished implementation starts, loads the model, opens the camera and is ready to scan in a few "
          "seconds; in the team's logged sessions the model loaded in 2.8 s and 3.3 s. Both interaction modes, all "
          "five commands, the three phrase languages, camera loss handling, metrics logging and the five "
          "utility scripts are working. Custom classes, distance calibration and field trials remain open, as "
          "discussed in the Conclusion."),

    ("h2", "8.6 Representative Code Snippets"),
    ("p", "The following extracts are copied unchanged from the project files."),
    ("code", "Snippet 8.1: Pinhole distance estimate (blind_assist/alert_manager.py)",
     "        category = category or self._category_for(d.class_name)\n"
     "        heights = self.cfg.object_heights_m\n"
     "        # a specific model class (e.g. \"bus\") overrides its category's height (e.g. \"vehicle\")\n"
     "        real_h = heights.get(d.class_name) or (heights.get(category) if category else None)\n"
     "        if not real_h or d.box_height <= 0 or d.frame_h <= 0 or d.touches_vertical_edge():\n"
     "            return None\n"
     "        focal_px = (d.frame_h / 2.0) / math.tan(math.radians(self.vertical_fov_deg) / 2.0)\n"
     "        return real_h * focal_px / d.box_height\n"),
    ("code", "Snippet 8.2: Priority score (blind_assist/alert_manager.py)",
     "        category = self._category_for(d.class_name)\n"
     "        base = self.cfg.priority_map.get(category, 10)\n"
     "        proximity_bonus = {\"near\": 30, \"medium\": 15, \"far\": 0}[proximity]\n"
     "        center_bonus = 10 if direction == \"center\" else 0\n"
     "        approach_bonus = 25 if approaching else 0\n"
     "        return base + proximity_bonus + center_bonus + approach_bonus\n"),
    ("code", "Snippet 8.3: Box growth over a time window (blind_assist/tracker.py)",
     "    def growth_ratio(self, now: float, window: float, min_span: float) -> Optional[float]:\n"
     "        \"\"\"Box-area ratio now vs. the oldest sample within `window` seconds; None if too little history.\"\"\"\n"
     "        samples = [(t, a) for t, a in self.history if now - t <= window]\n"
     "        if len(samples) < 2:\n"
     "            return None\n"
     "        (t0, a0), (t1, a1) = samples[0], samples[-1]\n"
     "        if t1 - t0 < min_span or a0 <= 0:\n"
     "            return None\n"
     "        return a1 / a0\n"),
    ("code", "Snippet 8.4: Interruptible SAPI speech (blind_assist/tts_service.py)",
     "        voice.Rate = boost\n"
     "        voice.Speak(item.text, SVSF_ASYNC | (SVSF_PURGE_BEFORE_SPEAK if item.interrupt else 0))\n"
     "        # wait for completion, but give up early if a newer phrase wants to interrupt\n"
     "        while not voice.WaitUntilDone(50):\n"
     "            if self._gen != item.gen:\n"
     "                voice.Speak(\"\", SVSF_ASYNC | SVSF_PURGE_BEFORE_SPEAK)\n"
     "                log.debug(\"Interrupted: %s\", item.text)\n"
     "                return\n"),
    ("code", "Snippet 8.5: Choosing what to speak (blind_assist/main.py)",
     "        chosen = self.alerts.select_alerts(relevant, bypass_cooldown=manual)\n"
     "        urgent = any(a.urgent for a in chosen)\n"
     "        # in continuous mode don't pile up non-urgent phrases behind one still playing;\n"
     "        # they'll be re-evaluated on the next inference\n"
     "        if chosen and not manual and not urgent and not self.tts.is_idle():\n"
     "            chosen = []\n"),

    ("h2", "8.7 User Interface Description"),
    ("p", "The system has two interfaces. For the blind user the interface is audio plus keys: every state is "
          "spoken, and the controls are those of Table 13. For a sighted helper the preview window titled “Smart "
          "Blind Assistance - Preview” shows what the system sees. When run with `--no-preview` the terminal shows "
          "the log lines and accepts the same keys. Figures 8.1 and 8.2 are to be captured from the running "
          "application."),
    ("figure", "screenshot", "Capture instruction",
     "Run 'python -m blind_assist.main --no-preview' in a terminal with the laptop webcam connected. Capture the "
     "whole terminal window after the line 'Ready in BUTTON mode.' has appeared, then press Space once with a "
     "person in front of the camera and capture again so that the 'Selected alert (cooldown bypassed)' and "
     "'Spoke (SAPI)' lines are visible.",
     "Terminal output of the system started with --no-preview"),
    ("figure", "screenshot", "Capture instruction",
     "Run 'python -m blind_assist.main' (button mode with preview). Capture the window 'Smart Blind Assistance - "
     "Preview' in the idle state, showing the status banner '[BUTTON] Ready - Click Button or Press [SPACE]', the "
     "LEFT / AHEAD / RIGHT guide lines and the blue '[ CLICK / SPACE ] Recognize & Speak' button at the bottom.",
     "Preview window in button mode, idle"),

    ("h2", "8.8 Challenges Faced and Solutions"),
    ("p", "Table 17 lists the main technical difficulties evident in the design and how the code resolves them."),
    ("table", "Challenges faced and solutions",
     ["Challenge", "Solution in the code"],
     [
         ["Speech blocked the detection loop", "Dedicated TTS worker thread with a bounded queue"],
         ["Urgent warnings had to wait behind long sentences", "SAPI asynchronous speech with purge flag and generation counter"],
         ["COM objects fail when used from another thread", "Speech engine created and used only inside the worker thread"],
         ["Same object announced again and again", "Cooldown per (category, direction) with escalation override"],
         ["Approach decided from a single noisy frame", "Minimum 0.3 s span and 1.2 s window in growth_ratio"],
         ["Distance wrong for objects cut off by the frame", "touches_vertical_edge check with area-based fallback"],
         ["Clicker keys arrive as extended codes", "Separate maps for cv2.waitKeyEx and msvcrt two-byte codes"],
         ["Tests needed without camera, model or audio", "Lazy Ultralytics import, injected clock, fake speech engine"],
         ["Configuration typos silently ignored", "Strict unknown-key and type checks with helpful messages"],
         ["App launched from another folder could not find files", "Paths resolved against PROJECT_ROOT"],
     ], [7.0, 9.4]),

    # =====================================================================
    ("chapter", 9, "TESTING"),
    ("p", "Testing was carried out at three levels: automated unit tests of the pure logic, integration runs of "
          "the real session loop with the camera replaced by a video, and system tests of the complete program "
          "through its command line. All runs reported here were made on 15 November 2026 in the isolated "
          "environment described in Section 8.4."),

    ("h2", "9.1 Unit Testing"),
    ("p", "The suite in `tests/` uses pytest. It replaces hardware with small stand-ins: hand-built `Detection` "
          "objects, a `FakeBox` imitating Ultralytics output, a `FakeEngine` imitating pyttsx3, and a dictionary "
          "clock passed as `time_fn`. Running `pytest -v` collected 73 tests, all of which passed in 0.86 s. Table "
          "18 shows how the tests are distributed."),
    ("table", "Automated unit tests by file",
     ["Test file", "Tests", "What is checked"],
     [
         ["test_alert_manager.py", "10", "Class filter, priority order, cooldown, bypass, escalation, approach, multi-alert, unknown names"],
         ["test_config_manager.py", "7", "Full load, defaults, invalid confidence, empty class map, negative cooldown, interaction mode"],
         ["test_config_validation.py", "15", "Shipped config, 11 invalid-config cases, broken YAML, missing file, path resolution"],
         ["test_direction_and_proximity.py", "12", "Left / right / center and boundary, area proximity, pinhole distance, edge cut-off, class height override"],
         ["test_phrases.py", "7", "Distance rounding, Hindi and Punjabi phrases, language completeness, scene summary"],
         ["test_tracker.py", "5", "IoU, track identity, category separation, expiry, minimum time span"],
         ["test_tts_phrase_builder.py", "5", "English phrase forms"],
         ["test_tts_service.py", "4", "SAPI rate mapping, order and urgent rate, flush, shutdown"],
         ["test_misc.py", "4", "Box parsing and clamping, frame conversion, log pruning, announcement joining"],
         ["test_controls.py", "2", "Character and extended key mapping"],
         ["test_ui.py", "2", "Button geometry, overlay drawing colours"],
         ["Total", "73", "73 passed, 0 failed, 0.86 s"],
     ], [5.4, 1.6, 9.4]),

    ("h2", "9.2 Integration Testing"),
    ("p", "To test the modules together without a webcam, the team wrote a harness (`report_build/session_harness.py`) "
          "that runs the real `Session` class from `main.py` but substitutes a camera object reading "
          "`bus_zoom.mp4` at 100 ms per frame. The SAPI voice was real but set to volume 0, terminal keys were "
          "disabled and commands were injected at fixed frames, and logs were written outside the project's "
          "`logs/` folder. The project's own `scripts/benchmark.py` was also run on the same video. These runs "
          "exercise configuration, model loading, warm-up, preprocessing, detection, tracking, selection, phrase "
          "composition, the speech queue, metrics logging and shutdown."),

    ("h2", "9.3 System Testing"),
    ("p", "System tests ran the program exactly as a user would, with `python -m blind_assist.main`, against "
          "deliberately faulty conditions: a configuration with a misspelt key, a missing configuration file, and a "
          "camera index (9) at which no device exists. The live webcam path and audible speech were not exercised "
          "in this round, so that the tests could run unattended; they are covered by the team's own session logs "
          "of 30 September and 10 November 2026 and remain to be documented with screenshots."),

    ("h2", "9.4 Test Cases"),
    ("p", "Table 19 lists representative test cases with their inputs and the results observed."),
    ("table", "Test cases",
     ["ID", "Description", "Input", "Expected result", "Actual result", "Status"],
     [
         ["TC01", "Direction left", "Box 0–100 px in 640 px frame", "left", "left", "Pass"],
         ["TC02", "Center boundary", "Box centre at 0.33 of width", "center", "center", "Pass"],
         ["TC03", "Area proximity", "Box 400 × 400 in 640 × 480", "near (area 0.52)", "near", "Pass"],
         ["TC04", "Pinhole distance", "Person box for 3 m at 48° FOV", "3.0 m ± 2%", "within tolerance", "Pass"],
         ["TC05", "Cut-off box", "Person box touching top edge", "distance None", "None", "Pass"],
         ["TC06", "Priority order", "Near center person and far corner car", "person first (110 > 100)", "person", "Pass"],
         ["TC07", "Cooldown", "Same person again after 1 s", "suppressed", "None returned", "Pass"],
         ["TC08", "Cooldown expiry", "Same person after 5 s", "announced", "alert returned", "Pass"],
         ["TC09", "Escalation", "Person far then near within 1 s", "re-announced as near", "near alert", "Pass"],
         ["TC10", "Approach", "Car box area ×1.78 in 0.5 s", "approaching, urgent", "approaching, urgent", "Pass"],
         ["TC11", "Track expiry", "Same box after 2 s, TTL 1 s", "new track id", "new id", "Pass"],
         ["TC12", "Hindi phrase", "person, center, near, hi", "व्यक्ति सामने, पास में", "same", "Pass"],
         ["TC13", "Scene summary", "2 persons ahead, chair left, bag right", "“2 people ahead, chair on the left, bag on the right”", "same", "Pass"],
         ["TC14", "Speech flush", "5 queued phrases then flush", "at most 2 spoken, last is “latest”", "as expected", "Pass"],
         ["TC15", "Unknown config key", "camera: widht: 640", "ConfigError “Unknown key”", "ConfigError", "Pass"],
         ["TC16", "Clicker key", "cv2 code 0x220000 (PageDown)", "scan", "scan", "Pass"],
     ], [1.3, 2.8, 3.6, 3.4, 3.0, 1.3]),

    ("h2", "9.5 Overall Testing Outcome"),
    ("p", "All 73 unit tests passed. Every integration and system run behaved as designed in its main path: "
          "configuration errors were reported clearly with exit code 1, a missing camera was announced and the "
          "program exited cleanly, button and continuous sessions produced the expected announcements, and the "
          "end of the video was treated as a lost camera. The runs also exposed four defects and two minor "
          "inconsistencies, listed in Section 9.7, none of which affects the correctness of the warnings "
          "themselves."),

    ("h2", "9.6 Additional Test Cases"),
    ("p", "Table 20 records the integration and system tests run through the command line and the harness."),
    ("table", "Additional integration and system test cases",
     ["ID", "Description", "Input", "Expected result", "Actual result", "Status"],
     [
         ["ST01", "Misspelt configuration key", "--config typo.yaml (camera.widht)", "Clear error, exit 1", "“Unknown key(s) in 'camera': widht (valid keys: …)”, exit 1", "Pass"],
         ["ST02", "Missing configuration", "--config none.yaml", "Clear error, exit 1", "“Config file not found: …”, exit 1", "Pass"],
         ["ST03", "No camera present", "device_index 9", "Spoken failure, exit 1", "“Camera not available. Please check the camera and restart” spoken, exit 1 after 9.5 s", "Pass"],
         ["ST04", "Class names valid", "Shipped class_map with yolov8n.pt", "No warning", "unknown_class_names = []", "Pass"],
         ["IT01", "Continuous session", "bus_zoom.mp4, 100 frames", "Announcements, no errors", "100 inferences, 3 announcements, 0 errors", "Pass"],
         ["IT02", "Button session", "Scan at frames 10 and 12, describe 30, help 45, quit 70", "Two scans spoken, summary spoken, exit 0", "As expected; second scan interrupted the first", "Pass"],
         ["IT03", "Camera lost", "End of video", "Loss detected, exit 1", "“Invalid frame from camera” then “Camera unavailable after reconnect attempts”", "Pass"],
         ["IT04", "Shutdown phrase", "Quit while help is playing", "“Shutting down” spoken", "Not spoken; session ended 5.0 s after summary", "Fail (D1)"],
         ["IT05", "Benchmark script", "benchmark.py at imgsz 640, 416, 320", "Runs and reports figures", "21.1, 30.9, 44.2 frames/s", "Pass"],
     ], [1.3, 2.8, 3.4, 2.8, 4.6, 1.5]),

    ("h2", "9.7 Defects Found and Resolved"),
    ("p", "Table 21 lists the defects found during the test runs of 15 November 2026. They were found while this "
          "report was being prepared, after the code was frozen, so none has yet been fixed; the table gives the "
          "cause and the recommended correction so that the team can resolve them."),
    ("table", "Defects found",
     ["ID", "Defect", "Cause", "Recommended fix", "Status"],
     [
         ["D1", "“Shutting down” is not spoken when quitting during a long phrase or after a camera failure", "TTSService.shutdown joins the worker with a 5 s timeout; the daemon thread is killed at exit while a long phrase is still playing", "Flush before the final phrase or lengthen the timeout for the final phrase", "Open"],
         ["D2", "Interrupted phrases are logged as “Spoke (SAPI)”", "The worker logs after _speak_sapi returns, whether or not it was interrupted", "Return a flag from _speak_sapi and log “Interrupted” instead", "Open"],
         ["D3", "“Selected alert” logged 134 times in a run with 3 announcements", "select_alerts logs at INFO before main.py drops non-urgent alerts while speech is busy", "Log selection at DEBUG, or log in main.py only after speaking", "Open"],
         ["D4", "Distance overestimated for people cut off at the waist", "touches_vertical_edge uses a 3 px margin; in zidane.jpg boxes end 7–8 px above the bottom edge", "Widen the margin, e.g. to 2% of frame height", "Open"],
         ["D5", "4.5 m spoken as “4 meters” but 5.5 m as “6 meters”", "Python round() rounds halves to the nearest even number", "Use floor(x + 0.5)", "Open (minor)"],
         ["D6", "Two different 95th-percentile formulas", "main.py uses index min(n−1, int(0.95n)); benchmark.py uses int(0.95n)−1", "Share one helper function", "Open (minor)"],
     ], [1.0, 3.8, 4.6, 4.6, 1.6]),

    # =====================================================================
    ("chapter", 10, "INTERPRETATION OF RESULTS"),
    ("p", "This chapter presents each output of the system in turn and interprets the measured values. All "
          "numbers come from the runs of 15 November 2026 on the AMD Ryzen 9 5900HS laptop with PyTorch on the "
          "CPU, or from the team's earlier session logs where stated. Screenshots of the live application are "
          "still to be captured; their placeholders describe exactly what each must show."),

    ("h2", "10.1 Preview Window After a Scan"),
    ("p", "Figure 10.1 is to show the preview window immediately after a scan. Announced objects are outlined in "
          "red with their estimated distance, other relevant objects in amber, and the status banner repeats the "
          "spoken sentence. This view lets a sighted helper confirm that the spoken direction matches the zone in "
          "which the box lies."),
    ("figure", "screenshot", "Capture instruction",
     "Run 'python -m blind_assist.main' in button mode. Have one person stand about 2 m in front of the camera, "
     "slightly to the left, with a chair visible on the right. Press Space and capture the preview window within 3 "
     "seconds, so that the red box with label 'person NN% ~X.Xm', the amber chair box, the banner beginning "
     "'[BUTTON] Detected:' and the latency text at top right are all visible.",
     "Preview window after a scan, with announced and other detections"),

    ("h2", "10.2 Detections and Spoken Output on Sample Images"),
    ("p", "Table 22 shows what the system detected and what it would say for the two sample images at the shipped "
          "settings, in all three languages."),
    ("table", "Detections and announcements on sample images (imgsz 640)",
     ["Image", "Detections (confidence)", "Spoken on scan (English)", "Hindi", "Punjabi"],
     [
         ["bus.jpg", "bus 0.87; person 0.87, 0.85, 0.83", "vehicle ahead, 7 meters. person ahead, 5 meters", "वाहन सामने, 7 मीटर. व्यक्ति सामने, 5 मीटर", "ਵਾਹਨ ਸਾਹਮਣੇ, 7 ਮੀਟਰ. ਵਿਅਕਤੀ ਸਾਹਮਣੇ, 5 ਮੀਟਰ"],
         ["zidane.jpg", "person 0.84, 0.82", "person ahead, 2.5 meters. person on the right, 2 meters", "व्यक्ति सामने, 2.5 मीटर. व्यक्ति दाईं ओर, 2 मीटर", "ਵਿਅਕਤੀ ਸਾਹਮਣੇ, 2.5 ਮੀਟਰ. ਵਿਅਕਤੀ ਸੱਜੇ ਪਾਸੇ, 2 ਮੀਟਰ"],
     ], [2.0, 3.4, 4.0, 3.5, 3.5]),
    ("p", "For `bus.jpg` the bus is announced first, as intended: its base priority of 100 plus the centre bonus "
          "gives 110, against 80 for the centre person. Only two of the four objects are spoken, and the describe "
          "command gave the complete picture: “vehicle ahead, person ahead, person on the left, person on the "
          "right”. For `zidane.jpg` the spoken distances of 2.5 m and 2 m are too large for two people who fill "
          "the frame. Both are cut off at the waist, but their boxes end 7 to 8 pixels above the bottom edge, "
          "outside the 3-pixel margin, so the code treats a half-body box as a full person (defect D4). This is "
          "the clearest measured example of how the distance estimate can mislead."),

    ("h2", "10.3 Detection Latency and Throughput"),
    ("p", "Table 23 gives the detector time over 30 runs per image and the end-to-end figures from "
          "`scripts/benchmark.py` on the 100-frame video, for the three input sizes the README recommends."),
    ("table", "Latency and throughput by input size (CPU)",
     ["imgsz", "Detector median / p95, bus.jpg (ms)", "Detector median / p95, zidane.jpg (ms)", "Pipeline median / p95 / max, video (ms)", "Throughput, video (frames/s)"],
     [
         ["640", "45.6 / 49.9", "39.3 / 43.6", "45 / 50 / 62", "21.1"],
         ["416", "27.0 / 30.3", "25.2 / 26.4", "30 / 34 / 38", "30.9"],
         ["320", "20.0 / 22.2", "19.0 / 21.0", "20 / 24 / 33", "44.2"],
     ], [1.6, 3.6, 3.6, 4.0, 3.6]),
    ("p", "Figures 10.2 and 10.3 present the same measurements graphically. At the default size the system "
          "processes about 21 frames per second, which agrees with the README's reference of about 42 ms median, "
          "49 ms p95 and 21 frames per second. Reducing the input to 320 pixels more than halves the latency. "
          "The alert, tracking and phrase logic adds almost nothing: building alerts for four detections took "
          "26.3 µs, about one two-thousandth of the detector time."),
    ("figure", "chart", "Image generation prompt",
     "Grouped vertical bar chart. Title 'Median detector time by input size'. X-axis title 'Input size (pixels)' "
     "with categories '640', '416', '320'. Y-axis title 'Median time (ms)', range 0 to 50. Two bars per category: "
     "series 'bus.jpg' with values 45.6, 27.0, 20.0 and series 'zidane.jpg' with values 39.3, 25.2, 19.0. Value "
     "labels on top of each bar. Legend at top right. Plain black, grey and white bars, white background, "
     "sans-serif labels, no decorative elements.",
     "Median detector time by input size"),
    ("figure", "chart", "Image generation prompt",
     "Vertical bar chart. Title 'End-to-end throughput (benchmark.py, 100 frames)'. X-axis title 'Input size "
     "(pixels)' with categories '640', '416', '320'. Y-axis title 'Frames per second', range 0 to 50. Values 21.1, "
     "30.9, 44.2 with value labels on the bars. Plain grey bars, white background, sans-serif labels, no "
     "decorative elements.",
     "Throughput by input size"),
    ("p", "Lower input sizes changed the detections slightly. On `bus.jpg` the lowest person confidence fell "
          "from 0.83 at 640 pixels to 0.50 at 416 and 0.64 at 320, and on `zidane.jpg` the lower of the two "
          "confidences fell from 0.82 to 0.71 at 416 pixels. All objects were still found at the 0.45 threshold, "
          "but a smaller input leaves less margin above it, so 416 pixels is a reasonable compromise on slower "
          "machines."),

    ("h2", "10.4 Approach Detection"),
    ("p", "To test approach detection, six frames zoomed progressively into `bus.jpg` were passed through the "
          "alert manager with a simulated 0.2 s between frames and the cooldown active, as in continuous mode. "
          "Table 24 shows the bus's box area and what the system chose to say at each step."),
    ("table", "Approach sequence on progressively zoomed frames",
     ["Time (s)", "Zoom", "Bus box area fraction", "Spoken"],
     [
         ["0.0", "1.00", "0.470", "vehicle ahead, 7 meters. person ahead, 5 meters"],
         ["0.2", "1.10", "0.542", "person on the left, 4 meters. person on the right, 6 meters"],
         ["0.4", "1.20", "0.561", "person on the left, 4 meters, approaching"],
         ["0.6", "1.30", "0.608", "person on the left, 3 meters, approaching"],
         ["0.8", "1.45", "0.702", "vehicle ahead, 5 meters, approaching"],
         ["1.0", "1.60", "0.757", "(nothing; cooldown, no escalation)"],
     ], [1.8, 1.6, 3.4, 9.6]),
    ("p", "Figure 10.4 plots the bus's box area against time. The bus was first spoken at 0.0 s and then held "
          "back by its 3 s cooldown. At 0.6 s its area ratio was 0.608/0.470 = 1.29, just under the 1.3 threshold, "
          "so it stayed silent; at 0.8 s the ratio reached 1.49, the bus was flagged as approaching, and the "
          "escalation rule re-announced it despite the cooldown. At 0.6 s the left-hand person was re-announced "
          "because its distance crossed 3.5 m into the medium band. At 1.0 s nothing new had happened and "
          "nothing was said, which is exactly the quiet behaviour the cooldown is meant to give."),
    ("figure", "chart", "Image generation prompt",
     "Line chart with markers. Title 'Bus box area during simulated approach'. X-axis title 'Time (s)' with points "
     "0.0, 0.2, 0.4, 0.6, 0.8, 1.0. Y-axis title 'Box area (fraction of frame)', range 0.4 to 0.8. Values 0.470, "
     "0.542, 0.561, 0.608, 0.702, 0.757. Horizontal dashed reference line at 0.611 labelled 'approach threshold "
     "(1.3 x 0.470)'. Annotate the point at 0.8 s 'flagged approaching'. Black line, white background, sans-serif "
     "labels, no decorative elements.",
     "Bus box area during simulated approach"),
    ("p", "In the continuous-mode session on the full video, where the zoom grows slowly over about 16 seconds, "
          "no object was ever marked approaching. The box area grew by only about 8% per 1.2 s window, well below "
          "30%, so this is the correct result: slow drift is not reported as a threat. Figure 10.5 is to show the "
          "APPROACHING label on a real approach."),
    ("figure", "screenshot", "Capture instruction",
     "Run 'python -m blind_assist.main --continuous'. Have a person start about 4 m from the camera and walk "
     "briskly towards it. Capture the preview window at the moment a red box with the label ending 'APPROACHING' "
     "appears and the banner reads '[CONTINUOUS] Detected: person ahead, ..., approaching'.",
     "Continuous mode warning for an approaching person"),

    ("h2", "10.5 Session Metrics"),
    ("p", "Table 25 summarises the metrics logged by the real `Session` class in the harness runs and in the "
          "team's own sessions."),
    ("table", "Session metrics from logged runs",
     ["Run", "Model load (s)", "Inferences", "Mean / max latency (ms)", "Announcements", "Errors"],
     [
         ["Continuous, bus_zoom.mp4", "3.5", "100", "53 / 101", "3", "0"],
         ["Button, scripted commands", "5.4", "3", "68 / 76", "2", "0"],
         ["No camera (index 9)", "3.3", "0", "–", "0", "0"],
         ["Team session, 30 Sep 2026", "2.8", "not logged", "–", "–", "–"],
         ["Team session, 10 Nov 2026", "3.3", "not logged", "–", "–", "–"],
     ], [4.6, 2.4, 2.2, 3.2, 2.4, 1.6]),
    ("p", "The mean latency inside the session (53 ms) is a little higher than in the benchmark (45 ms), probably because "
          "the speech thread and frame pacing run concurrently. Only 3 announcements were made from 100 "
          "inferences, which shows the combined effect of the cooldown and of dropping non-urgent alerts while "
          "speech is playing. The spoken sentences were “vehicle ahead, 6 meters. person ahead, 4 meters”, then "
          "“vehicle ahead, 5 meters. person on the left, 3 meters” and “vehicle ahead, 4 meters. person on the "
          "left, 3 meters”, tracking the simulated walk towards the bus. The interval at which metrics are "
          "written was shortened to 5 s for the harness runs."),

    ("h2", "10.6 Failure Handling"),
    ("p", "Figure 10.6 is to show the session log of a start without a camera. In the measured run the model "
          "loaded in 3.3 s, the camera at index 9 could not be opened, the message “Camera not available. Please "
          "check the camera and restart” was spoken, and the program exited with code 1 after 9.5 s. The same run "
          "shows defect D1: the session ended exactly 5 s after the summary without “Shutting down” being spoken."),
    ("figure", "screenshot", "Capture instruction",
     "Open the newest file in the logs folder after unplugging the webcam (or setting camera.device_index to an "
     "unused index) and running 'python -m blind_assist.main --no-preview'. Capture the text editor window showing "
     "the lines 'Detection model(s) loaded in', 'Failed to open camera at device_index=', 'Could not open camera; "
     "exiting', 'Session summary: 0 inferences' and 'Spoke (SAPI): Camera not available. Please check the camera "
     "and restart'.",
     "Session log for a start without a camera"),

    ("h2", "10.7 Automated Test Results"),
    ("p", "Figure 10.7 is to show the pytest summary, and Figure 10.8 shows how the 73 passing tests are spread "
          "across the test files, as listed in Table 18. The heaviest coverage is on configuration validation (22 "
          "tests across two files) and on direction, distance and alert selection (22 tests), which are the "
          "parts where a silent error would most directly mislead the user."),
    ("figure", "screenshot", "Capture instruction",
     "In the project folder, with the virtual environment active, run 'pytest -v'. Capture the terminal showing "
     "the last test lines and the final summary line '73 passed'.",
     "pytest summary showing all tests passing"),
    ("figure", "chart", "Image generation prompt",
     "Horizontal bar chart. Title 'Automated tests per file (73 total, all passing)'. Y-axis title 'Test file', "
     "X-axis title 'Number of tests', range 0 to 16. Bars in this order with value labels: "
     "'test_config_validation.py' 15, 'test_direction_and_proximity.py' 12, 'test_alert_manager.py' 10, "
     "'test_config_manager.py' 7, 'test_phrases.py' 7, 'test_tracker.py' 5, 'test_tts_phrase_builder.py' 5, "
     "'test_tts_service.py' 4, 'test_misc.py' 4, 'test_controls.py' 2, 'test_ui.py' 2. Plain grey bars, white "
     "background, sans-serif labels, no decorative elements.",
     "Automated tests per file"),

    ("h2", "10.8 Module-wise Output Analysis"),
    ("p", "Table 26 summarises the observed output of each module and the evidence for it."),
    ("table", "Module-wise output analysis",
     ["Module", "Observed output", "Evidence"],
     [
         ["config_manager", "Shipped file loads; 11 kinds of invalid input rejected with specific messages", "15 + 7 tests; ST01, ST02"],
         ["camera_manager", "Opens at requested or actual size; failure reported", "Team log (1280 × 720); ST03"],
         ["preprocessing", "Grey and BGRA converted; empty frames rejected", "test_misc; IT03"],
         ["detection_engine", "80 classes; 45.6 ms median at 640 px; boxes clamped", "Table 23; test_misc"],
         ["tracker", "Identity kept across frames; growth ratio 1.49 detected", "test_tracker; Table 24"],
         ["alert_manager", "Correct ranking, cooldown and escalation; 26.3 µs per call", "test_alert_manager; Table 24"],
         ["phrases", "Correct English, Hindi and Punjabi phrases", "test_phrases; Table 22"],
         ["tts_service", "Ordered, interruptible speech; final phrase can be cut off (D1)", "test_tts_service; IT02, IT04"],
         ["controls", "Keys and clicker codes mapped to commands", "test_controls"],
         ["ui", "Overlay drawn with correct colours", "test_ui; screenshots pending"],
         ["logger / main", "Logs, metrics and summary written; noisy selection log (D3)", "Harness logs"],
     ], [3.4, 7.6, 5.4]),

    ("h2", "10.9 Insights"),
    ("bullets", [
        "The detector, not the decision logic, sets the speed of the system; tuning `imgsz` is the effective lever.",
        "Distance is the weakest output: it depends on calibration, typical heights and complete boxes, and its "
        "error has not yet been measured.",
        "The cooldown and busy-speech rule reduce 100 inferences to 3 announcements without hiding escalations.",
        "Approach detection reacts to rapid growth within about one second and ignores slow drift, as intended.",
        "The policy of preferring distance over box area changes the result for large objects such as buses.",
    ]),

    ("h2", "10.10 Comparison with the Manual or Existing Approach"),
    ("p", "Table 27 compares the system with travel using a white cane alone, the usual existing practice."),
    ("table", "Comparison with the white cane alone",
     ["Aspect", "White cane alone", "Cane with this system"],
     [
         ["Detection range", "About one stride, ground level", "Whole camera view, including head height"],
         ["Object identity", "Inferred by touch", "Named: person, vehicle, bicycle, pole, chair, table, bag"],
         ["Moving objects", "Detected only on contact or by sound", "Flagged when box grows ≥ 1.3× within 1.2 s"],
         ["Distance information", "Contact only", "Estimate in metres (accuracy to be measured)"],
         ["Stairs and kerbs", "Detected reliably", "Not detected without custom weights"],
         ["Cost and dependence", "Very low; no power", "Laptop, webcam and battery needed"],
         ["Response time", "Immediate", "About 45 ms detection plus speech duration"],
     ], [3.8, 5.6, 7.0]),

    ("h2", "10.11 Discussion"),
    ("p", "The results show that the core idea works on ordinary hardware: the system recognises the configured "
          "categories, ranks them sensibly, speaks briefly, stays quiet when nothing changes and speaks again "
          "when a hazard comes closer. The measured speed leaves ample headroom, so on slower laptops the input "
          "size can be reduced before the user notices a difference."),
    ("p", "The results also show where the prototype is not yet ready for unsupervised use. Distance depends on an "
          "uncalibrated 48° field of view and on whole-body boxes, and the half-body case in `zidane.jpg` shows "
          "how far off it can be. COCO's lack of stairs and kerbs is a serious gap for outdoor use. The defects "
          "found are all in logging and shutdown rather than in the warnings, but they matter for a blind user who "
          "relies on the spoken confirmation that the program has closed. Finally, every result here comes from "
          "images and video rather than from walking with the device, so a field trial with a calibrated camera "
          "and visually impaired participants is the essential next step."),

    # =====================================================================
    ("unnumbered", "CONCLUSION"),
    ("p", "The project set out to turn a laptop webcam into an offline assistant that tells a visually impaired "
          "person what is ahead, where, how far and whether it is coming closer. The resulting system detects "
          "objects with YOLOv8n, maps them to seven mobility categories, estimates direction, distance and "
          "approach, ranks them, and speaks at most two warnings at a time in English, Hindi or Punjabi, with "
          "urgent warnings interrupting other speech. All 73 automated tests pass, the detector runs at a median "
          "of 45 ms per frame on the development CPU, and a simulated approach was flagged within 0.8 s."),
    ("h2", "Limitations"),
    ("bullets", [
        "Stairs, doors, potholes and kerbs are not detected because COCO does not contain them and no custom "
        "weights are shipped.",
        "Distance accuracy has not been measured; the 48° field of view is uncalibrated and the edge margin is "
        "too narrow for half-body boxes (D4).",
        "Pole detection is approximated through fire hydrants, stop signs and traffic lights.",
        "Approach detection needs repeated inferences, so a single button press cannot detect motion.",
        "No Hindi or Punjabi voice was installed on the test machine, so speech in those languages was not heard.",
        "The system has been tested only on Windows, on images and video, and not with blind users.",
        "The shutdown and logging defects D1 to D3 remain open.",
    ]),
    ("h2", "Future Enhancements"),
    ("bullets", [
        "Train custom weights for stairs, doors, potholes and kerbs with `scripts/train_custom.py` and add them "
        "through `model.extra_weights`.",
        "Calibrate the field of view with `scripts/calibrate_fov.py` and measure distance error at known distances.",
        "Replace the pinhole estimate with a depth camera or a learned monocular depth model.",
        "Port to a wearable single-board computer with a chest-mounted camera and bone-conduction earphones.",
        "Add haptic feedback for urgent warnings and more Indian languages, including Kannada.",
        "Fix defects D1 to D6 and add tests for them.",
        "Conduct a supervised field study with visually impaired participants.",
    ]),
    ("h2", "Summary of Work"),
    ("p", "The team surveyed assistive aids and detection techniques, designed a modular pipeline separating "
          "hardware from decision logic, implemented twelve modules and five utility scripts, wrote 73 automated "
          "tests, and measured latency, throughput, approach behaviour and failure handling. The work has "
          "produced a tested prototype, a set of measured baselines and a clear list of what remains to be done "
          "before field use."),
    ("h2", "Advantages of the System"),
    ("bullets", [
        "Runs offline on a laptop CPU with no recurring cost.",
        "Names obstacles and gives direction, estimated distance and approach in one short sentence.",
        "Avoids repetitive speech but never suppresses an escalating hazard.",
        "Interrupts less important speech for urgent warnings.",
        "Operable without sight using five keys or a two-button clicker.",
        "Fully configurable through a validated YAML file.",
    ]),
    ("h2", "Learning Outcomes"),
    ("bullets", [
        "We learnt how to deploy a pretrained detector and to measure, rather than assume, its speed on our hardware.",
        "We learnt to design the decision layer between detection and output, which proved harder than detection "
        "itself.",
        "We gained experience with threads, queues and COM objects for non-blocking, interruptible speech.",
        "We learnt to keep hardware out of core logic so that it could be tested automatically.",
        "We learnt that testing under faulty conditions reveals defects that normal runs hide.",
    ]),
]
