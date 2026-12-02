# Measured results (2026-11-15, AMD Ryzen 9 5900HS, 16 logical CPUs, 39.4 GiB RAM reported as 42,312,433,664 bytes, Windows 11, Python 3.14.4, torch 2.15.0+cpu, ultralytics 8.3.253, OpenCV 5.0.0)

## Tests (pytest -v, isolated venv report_build/venv)
73 collected, 73 passed, 0 failed, 0.86 s. Per file: alert_manager 10, config_manager 7, config_validation 15, controls 2,
direction_and_proximity 12, misc 4, phrases 7, tracker 5, tts_phrase_builder 5, tts_service 4, ui 2.
Slowest: test_speaks_in_order_and_urgent_is_faster 0.17 s.

## Model
yolov8n.pt 6,549,796 bytes, 80 classes; unknown_class_names for shipped class_map = [] (all 16 class names exist in COCO).
Load (measure.py) 1.92 s, warm-up 0.15 s. Load as logged by main.py: 3.3 s (no-camera run), 3.5 s (continuous harness), 5.4 s (button harness). Team logs: 2.8 s (2026-09-30), 3.3 s (2026-11-10).

## Detections on ultralytics sample images (imgsz 640, conf 0.45)
bus.jpg (810x1080): bus 0.87, person 0.87, person 0.85, person 0.83 -> 4 relevant
 alerts: vehicle center far 6.92 m prio 110 area 0.470; person center far 4.56 m prio 80; person left far 4.09 m prio 70; person right far 4.25 m prio 70
 spoken (button press): "vehicle ahead, 7 meters. person ahead, 5 meters"
 hi: "वाहन सामने, 7 मीटर. व्यक्ति सामने, 5 मीटर"; pa: "ਵਾਹਨ ਸਾਹਮਣੇ, 7 ਮੀਟਰ. ਵਿਅਕਤੀ ਸਾਹਮਣੇ, 5 ਮੀਟਰ"
 describe: "vehicle ahead, person ahead, person on the left, person on the right"
zidane.jpg (1280x720): person 0.84, person 0.82
 alerts: person center medium 2.67 m prio 95 area 0.558; person right medium 2.05 m prio 85 area 0.288
 spoken: "person ahead, 2.5 meters. person on the right, 2 meters"
 NOTE: both persons are cut at the waist by the bottom edge but boxes end at y=712/713 (frame 720), outside the 3 px margin -> distance computed from half-body height -> overestimates distance.

## Latency, detect() only, 30 runs each (median / p95 / max ms)
640: bus 45.6/49.9/53.2 ; zidane 39.3/43.6/44.2
416: bus 27.0/30.3/37.8 ; zidane 25.2/26.4/42.7
320: bus 20.0/22.2/30.4 ; zidane 19.0/21.0/26.2
Detections by imgsz: 416 bus: bus .89, person .87, .81, .50 ; 320 bus: person .85, bus .82, person .75, .64; zidane 416: .91,.71; 320: .81,.79
AlertManager.build_alerts on 4 detections: 26.3 microseconds per call.

## scripts/benchmark.py --video bus_zoom.mp4 (100 frames, 810x1080, zoom 1.0 -> 1.6)
640: model median 45 ms; pipeline median 45, p95 50, max 62 ms; 21.1 frames/s; vehicle 100, person 223
416: model median 29; pipeline 30 / 34 / 38; 30.9 frames/s; vehicle 100, person 203
320: model median 20; pipeline 20 / 24 / 33; 44.2 frames/s; vehicle 100, person 203

## Approach sequence (measure.py, zoom steps 1.0,1.1,1.2,1.3,1.45,1.6 at 0.2 s intervals, continuous selection with cooldown)
t0.0 "vehicle ahead, 7 meters. person ahead, 5 meters" (bus area 0.470)
t0.2 "person on the left, 4 meters. person on the right, 6 meters" (0.542)
t0.4 "person on the left, 4 meters, approaching" (0.561)
t0.6 "person on the left, 3 meters, approaching" (0.608) - escalated far->medium
t0.8 "vehicle ahead, 5 meters, approaching" (0.702) - bus ratio 0.702/0.470 = 1.49 >= 1.3
t1.0 nothing (cooldown, no escalation) (0.757)

## Session harness (real Session loop, video camera stub paced 100 ms/frame, SAPI volume 0, logs in report_build/sys_test/logs)
Continuous: 100 inferences, avg 53 ms, max 101 ms, 3 announcements, 0 errors; metrics windows: median 52/54/52 ms, p95 65/71/71 ms, loop 3.5/6.3/6.3 fps (fps capped by stub's 100 ms sleep).
 spoken: "vehicle ahead, 6 meters. person ahead, 4 meters"; "vehicle ahead, 5 meters. person on the left, 3 meters"; "vehicle ahead, 4 meters. person on the left, 3 meters"
 Slow zoom (area growth about 8% per 1.2 s) never flagged approaching - correct.
 End of video -> "Invalid frame from camera" -> reconnect False -> "Camera unavailable after reconnect attempts; stopping", exit 1.
 Observation: "Selected alert" logged at INFO 134 times although only 3 announcements, because main drops non-urgent alerts when TTS busy after select_alerts logs them.
Button: scans at frames 10 and 12, describe 30, help 45, quit 70. 3 inferences avg 68 ms max 76 ms, 2 announcements, 0 errors; quit -> exit 0.
 spoken: "vehicle ahead, 7 meters. person ahead, 4 meters" (interrupted by second scan), "vehicle ahead, 6 meters. person ahead, 4 meters", describe "vehicle ahead, 2 people on the left, person on the right".
Both runs: "Session ended" exactly 5.0 s after summary; "Shutting down" never logged as spoken -> TTSService.shutdown(timeout=5) expires while a long phrase (help / camera failure) is still playing; daemon thread killed.
Interrupted phrases are still logged as "Spoke (SAPI)" (worker logs after _speak_sapi returns, even on interruption).

## Entry point failure paths
typo config (camera.widht) -> "Failed to load config ...: Unknown key(s) in 'camera': widht (valid keys: ...)" exit 1
missing config -> "Config file not found: ..." exit 1
camera index 9 -> model loaded 3.3 s, "Failed to open camera at device_index=9", spoken "Camera not available. Please check the camera and restart", exit 1, wall 9.5 s
SAPI voices installed: Microsoft David Desktop, Microsoft Zira Desktop (English US). No Hindi/Punjabi voice installed on this machine.

## Not measured
- live webcam run, preview screenshots, real audio perception
- distance accuracy against ground truth (no calibration done; README says not measured)
- detection accuracy (mAP) on a labelled mobility dataset
- user study with visually impaired users
- Hindi / Punjabi speech output (no voice installed)
- custom weights (no dataset)
