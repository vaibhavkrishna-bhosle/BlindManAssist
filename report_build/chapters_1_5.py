# -*- coding: utf-8 -*-
"""Chapters 1-5. Block types: chapter, h2, h3, p, bullets, numbered, table, figure, code."""

DIAGRAM_STYLE = "Style: clean black-and-white technical diagram, white background, sans-serif labels, no decorative elements."

BODY_A = [
    # =====================================================================
    ("chapter", 1, "INTRODUCTION"),
    ("p", "Independent movement is one of the first abilities affected by loss of sight. A person who is blind must "
          "build a picture of the surroundings from touch, hearing and memory, and any object that was not there "
          "yesterday, such as a parked motorcycle, a chair left in a corridor or a person standing in a doorway, "
          "becomes a risk. The Global Burden of Disease analysis estimated that 43.3 million people were blind and "
          "295 million had moderate or severe vision impairment in 2020, and projected the number of blind people "
          "to reach 61.0 million by 2050 [1]. A large share of these people live in low- and middle-income "
          "countries, where expensive electronic travel aids are out of reach."),
    ("p", "This project builds a camera-based assistant that runs on an ordinary Windows laptop and speaks short, "
          "useful sentences about what lies ahead. The software, called the Smart Blind Assistance System in its "
          "source code, captures webcam frames, detects objects with the YOLOv8n neural network, decides which "
          "of them matter for walking, estimates their direction and distance, notices when one is getting "
          "closer, and speaks the most important ones, for example “person ahead, 2 meters” or “vehicle on the "
          "right, close, approaching”. After the model weights are present it works without an internet "
          "connection."),
    ("p", "The implementation is a Python package of twelve modules (2,001 lines) in the folder `blind_assist/`, "
          "supported by a YAML configuration file, five utility scripts and a test suite of 73 automated tests. "
          "This report describes the problem, the design choices visible in the code, the way each module works, "
          "and the results the team measured by running the system."),

    ("h2", "1.1 Background Study"),
    ("p", "Traditional mobility aids are the long white cane and the guide dog. The cane detects obstacles at "
          "ground level within about one stride but misses objects at chest or head height and gives no "
          "information about what the obstacle is. Guide dogs are effective but expensive to train and maintain. "
          "Electronic travel aids add sensors such as ultrasonic range finders, infrared, laser or cameras, and "
          "convert the readings into sound or vibration [2]."),
    ("p", "Range sensors report that something is near but not what it is. A camera combined with a trained object "
          "detector can name the object, which lets an aid give different warnings for a moving vehicle and a "
          "stationary chair. Single-stage detectors of the YOLO family made this practical on ordinary "
          "processors because they predict all boxes and classes in one pass of the network [8]. Detectors "
          "pretrained on the COCO dataset recognise 80 everyday categories, including people, vehicles and "
          "furniture [9], which overlap well with the obstacles met on Indian streets and inside buildings."),

    ("h2", "1.2 Literature Survey (Summary)"),
    ("p", "Surveys of assistive devices [2], [3], [4] agree that most systems either sense range without "
          "recognition or recognise objects without giving the user a usable sense of distance and urgency. "
          "Mocanu et al. combined ultrasonic sensors with a smartphone camera to warn about static and moving "
          "obstacles [5]. Lin et al. used an RGB-D camera and a separate deep-learning processor to guide users "
          "along walkable paths [6], and DeepNAVI ran lightweight detection models on a smartphone without a "
          "network connection [7]. Work outside assistive technology supplies the building blocks used here: "
          "YOLO detection [8], the COCO categories [9], IoU-based tracking [10] and distance estimation from a "
          "single camera [11]. Chapter 2 discusses each of these works in detail."),

    ("h2", "1.3 Motivation"),
    ("p", "Three observations motivated the project. First, a webcam and a laptop are already available to many "
          "students and families, while dedicated electronic aids are not. Second, a detector that can run at "
          "about 20 frames per second on a laptop CPU is freely available, so the hard part is no longer "
          "recognition but deciding what to say, when to say it and when to stay silent. Third, a spoken aid is "
          "only useful in the user's own language, and few prototypes offer Indian languages; this system "
          "includes phrase tables for English, Hindi and Punjabi."),

    ("h2", "1.4 Problem Statement"),
    ("p", "To design and implement an offline, low-cost software assistant that converts a live camera view into "
          "short, prioritised spoken warnings about mobility-relevant objects, stating what each object is, in "
          "which direction it lies, roughly how far away it is and whether it is approaching, while avoiding "
          "repetitive speech and remaining controllable by a blind user through simple key presses."),

    ("h2", "1.5 Aim and Objectives"),
    ("p", "The aim is a working, tested prototype that a visually impaired person can operate without sighted help "
          "once it is started. The objectives are:"),
    ("numbered", [
        "To capture frames from a USB or built-in webcam and recover automatically if the camera is disconnected.",
        "To detect objects with a pretrained YOLOv8n model and keep only the classes that matter for mobility.",
        "To estimate each object's direction (left, ahead, right), distance in metres and proximity band (near, "
        "medium, far).",
        "To recognise objects that are moving towards the user by tracking them across frames.",
        "To rank hazards, announce at most two at a time, and suppress repeats unless the danger increases.",
        "To speak the announcements in English, Hindi or Punjabi without blocking the detection loop, and to let "
        "urgent warnings interrupt less important speech.",
        "To support on-demand (button) and continuous scanning modes controlled by keyboard, presentation clicker "
        "or foot pedal.",
        "To make every threshold configurable and validated, log every session, and test the logic automatically.",
    ]),

    ("h2", "1.6 Organisation of the Report"),
    ("p", "Chapter 2 reviews ten published works and identifies the gap this project addresses. Chapter 3 explains "
          "the concepts the system relies on. Chapter 4 presents the methodology, compares it with existing aids "
          "and analyses feasibility and risk. Chapter 5 describes the data the system consumes and produces. "
          "Chapter 6 states the requirements, and Chapter 7 the design. Chapter 8 explains the implementation "
          "module by module, Chapter 9 the testing, and Chapter 10 interprets the measured results. The report "
          "closes with the conclusion and the references."),

    ("h2", "1.7 Scope of the Project"),
    ("p", "The project covers the complete software pipeline on a Windows laptop: capture, detection, alert "
          "selection, multilingual speech, input handling, configuration, logging, and validation and benchmark "
          "scripts. It recognises seven categories drawn from COCO: person, vehicle (car, motorcycle, bus, truck, "
          "train), bicycle, pole (approximated by fire hydrant, stop sign and traffic light), chair, table and bag. "
          "A training script for adding stairs, doors, potholes and curbs is included, but no such weights are "
          "shipped. Port to wearable hardware, navigation to a destination and trials with blind users are outside "
          "the present scope."),

    ("h2", "1.8 Significance of the Project"),
    ("p", "The system shows that useful obstacle announcements can be produced on commodity hardware with no "
          "network, no cloud service and no recurring cost. Its alert logic, which combines priority, a cooldown "
          "and escalation when a hazard comes closer, addresses a weakness often reported for detection-based aids: "
          "either too much speech or warnings that come too late. Because every rule is held in one validated "
          "configuration file, a trainer or family member can adapt the behaviour to a particular user without "
          "programming."),

    ("h2", "1.9 Expected Outcomes"),
    ("bullets", [
        "A runnable application started with `python -m blind_assist.main`, with button and continuous modes.",
        "Spoken announcements that name the object, direction, approximate distance and approach status.",
        "A strict configuration loader that rejects typing errors and out-of-range values at start-up.",
        "Measured latency and throughput figures for the target laptop at several input resolutions.",
        "An automated test suite that checks the alert, tracking, phrase, speech-queue and configuration logic "
        "without a camera, model or speaker.",
    ]),

    # =====================================================================
    ("chapter", 2, "LITERATURE SURVEY"),
    ("p", "The survey covers four survey and review papers on assistive devices, three complete assistive systems, "
          "and three works whose techniques are used directly in this project: single-stage detection, the COCO "
          "dataset, IoU tracking and monocular distance estimation. Each work is summarised below in the team's "
          "own words, followed by observations, a comparative table, the research gap and the way the proposed "
          "system differs."),

    ("h2", "2.1 Sensor-Based Assistive Devices for Visually-Impaired People: Current Status, Challenges, and Future Directions"),
    ("bullets", [
        "**Authors:** W. Elmannai and K. Elleithy",
        "**Year:** 2017",
        "**Published in:** Sensors, vol. 17, no. 3, Art. no. 565 [2]",
        "**Summary:** The paper compares wearable and portable aids that offer obstacle detection, obstacle "
        "avoidance and GPS-based orientation. Each device is examined for its strengths, weaknesses and reported "
        "accuracy. The authors conclude that no single device meets all user needs and list open issues such as "
        "cost, weight, battery life and the amount of training a user needs. The paper was useful for setting the "
        "comparison criteria used later in Table 1.",
    ]),
    ("h2", "2.2 Wearable Assistive Devices for Visually Impaired: A State of the Art Survey"),
    ("bullets", [
        "**Authors:** R. Tapu, B. Mocanu and T. Zaharia",
        "**Year:** 2020",
        "**Published in:** Pattern Recognition Letters, vol. 137, pp. 37–52 [3]",
        "**Summary:** This survey reviews wearable aids critically and classifies them using features and "
        "performance measures chosen together with the blind community. It distinguishes sensor-based from "
        "vision-based designs and stresses that user acceptance depends on low latency, hands-free operation and "
        "feedback that does not mask environmental sounds. The emphasis on short, non-intrusive feedback "
        "influenced the decision to cap announcements at two hazards.",
    ]),
    ("h2", "2.3 Tools and Technologies for Blind and Visually Impaired Navigation Support: A Review"),
    ("bullets", [
        "**Authors:** B. Kuriakose, R. Shrestha and F. E. Sandnes",
        "**Year:** 2022",
        "**Published in:** IETE Technical Review, vol. 39, no. 1, pp. 3–18 [4]",
        "**Summary:** The review groups indoor and outdoor navigation aids by underlying technology and finds that "
        "most proposed systems lack features that users consider essential for independent travel. It recommends "
        "designs that are portable, affordable and usable without extensive training. These recommendations "
        "support the choice of a laptop and webcam with keyboard or clicker control.",
    ]),
    ("h2", "2.4 When Ultrasonic Sensors and Computer Vision Join Forces for Efficient Obstacle Detection and Recognition"),
    ("bullets", [
        "**Authors:** B. Mocanu, R. Tapu and T. Zaharia",
        "**Year:** 2016",
        "**Published in:** Sensors, vol. 16, no. 11, Art. no. 1807 [5]",
        "**Summary:** The authors built a wearable aid that combines ultrasonic range sensors with a smartphone "
        "camera. Computer vision and machine learning identify static and moving objects, and acoustic warnings "
        "alert the user to danger. The prototype was evaluated with 21 visually impaired participants, who found "
        "it helpful and easy to learn. The work shows the value of fusing range with recognition, which the "
        "present system approximates with a single camera.",
    ]),
    ("h2", "2.5 Deep Learning Based Wearable Assistive System for Visually Impaired People"),
    ("bullets", [
        "**Authors:** Y. Lin, K. Wang, W. Yi and S. Lian",
        "**Year:** 2019",
        "**Published in:** Proc. IEEE/CVF ICCV Workshops, pp. 2549–2557 [6]",
        "**Summary:** The system uses a wearable RGB-D camera, an earphone, a separate processor for deep-learning "
        "inference and a smartphone. A model builds a semantic map and predicts a safe walking direction, which "
        "is spoken through the earphone, while the phone's touchscreen lets the user explore the layout of nearby "
        "objects. Experiments indoors and outdoors and user studies were reported. The depth camera gives true "
        "distance, but the extra hardware raises cost.",
    ]),
    ("h2", "2.6 DeepNAVI: A Deep Learning Based Smartphone Navigation Assistant for People with Visual Impairments"),
    ("bullets", [
        "**Authors:** B. Kuriakose, R. Shrestha and F. E. Sandnes",
        "**Year:** 2023",
        "**Published in:** Expert Systems with Applications, vol. 212, Art. no. 118720 [7]",
        "**Summary:** DeepNAVI runs compact deep-learning models on a smartphone carried on the body and reports "
        "obstacles with their position, distance and movement through wireless earphones, without needing an "
        "internet connection. A follow-up user study found that participants preferred DeepNAVI together with a "
        "white cane rather than either alone. The offline, single-device design is close in spirit to the "
        "present project.",
    ]),
    ("h2", "2.7 You Only Look Once: Unified, Real-Time Object Detection"),
    ("bullets", [
        "**Authors:** J. Redmon, S. Divvala, R. Girshick and A. Farhadi",
        "**Year:** 2016",
        "**Published in:** Proc. IEEE CVPR, pp. 779–788 [8]",
        "**Summary:** YOLO treats detection as a single regression from the whole image to box coordinates and "
        "class probabilities, so one forward pass of a convolutional network finds all objects. This made "
        "real-time detection possible and started the family of models of which YOLOv8n, used in this project, "
        "is a recent small member.",
    ]),
    ("h2", "2.8 Microsoft COCO: Common Objects in Context"),
    ("bullets", [
        "**Authors:** T.-Y. Lin, M. Maire, S. Belongie, J. Hays, P. Perona, D. Ramanan, P. Dollár and C. L. Zitnick",
        "**Year:** 2014",
        "**Published in:** Computer Vision – ECCV 2014, LNCS vol. 8693, pp. 740–755 [9]",
        "**Summary:** COCO is a large dataset of everyday scenes with objects labelled in their natural context. "
        "Its 80 detection categories define what the pretrained `yolov8n.pt` can recognise. The absence of "
        "stairs, doors, potholes and curbs from COCO explains the main coverage limitation of this project.",
    ]),
    ("h2", "2.9 High-Speed Tracking-by-Detection Without Using Image Information"),
    ("bullets", [
        "**Authors:** E. Bochinski, V. Eiselein and T. Sikora",
        "**Year:** 2017",
        "**Published in:** Proc. IEEE AVSS, pp. 1–6 [10]",
        "**Summary:** The paper shows that when a detector is reliable, objects can be followed between frames by "
        "linking each detection to the previous box with the highest overlap (intersection over union), without "
        "looking at pixel appearance. The method is extremely cheap. The tracker in `tracker.py` follows the same "
        "idea, adding a per-category restriction and a history of box sizes to detect approach.",
    ]),
    ("h2", "2.10 DisNet: A Novel Method for Distance Estimation from Monocular Camera"),
    ("bullets", [
        "**Authors:** M. A. Haseeb, J. Guan, D. Ristić-Durrant and A. Gräser",
        "**Year:** 2018",
        "**Published in:** Proc. 10th PPNIV Workshop at IEEE/RSJ IROS [11]",
        "**Summary:** DisNet estimates the distance to detected objects from a single camera by feeding features "
        "of the bounding box, together with typical object dimensions, to a small neural network trained against "
        "laser range measurements. It confirms that box size and known object size carry useful distance "
        "information. The present system uses the simpler closed-form pinhole relation instead of a trained "
        "network, because no ground-truth range data was available.",
    ]),

    ("h2", "2.11 Observations from the Survey"),
    ("bullets", [
        "Range-only aids warn early but cannot name the obstacle; recognition-only aids name it but rarely say how "
        "close it is or whether it is moving [2], [3].",
        "Systems with true depth [5], [6] need extra sensors or processors, which raises cost and weight.",
        "Smartphone and laptop solutions [7] show that offline, on-device detection is now feasible.",
        "Few published aids describe how they decide what not to say; repeated announcements are a known "
        "annoyance that the surveys mention only in passing [3], [4].",
        "None of the surveyed systems offers Hindi or Punjabi output.",
    ]),

    ("h2", "2.12 Comparative Summary"),
    ("p", "Table 1 compares the surveyed assistive works with the proposed system on the criteria that matter "
          "most for this project."),
    ("table", "Comparative summary of surveyed assistive systems",
     ["Work", "Sensing", "Recognises object type", "Distance", "Approach warning", "Extra hardware", "Language"],
     [
         ["Elmannai and Elleithy [2]", "Survey of many sensors", "Varies", "Varies", "Varies", "Varies", "–"],
         ["Tapu et al. [3]", "Survey of wearables", "Varies", "Varies", "Varies", "Varies", "–"],
         ["Kuriakose et al. [4]", "Review of navigation aids", "Varies", "Varies", "Varies", "Varies", "–"],
         ["Mocanu et al. [5]", "Ultrasonic + phone camera", "Yes", "Ultrasonic range", "Static and moving objects identified", "Ultrasonic sensors", "Not stated"],
         ["Lin et al. [6]", "RGB-D camera", "Semantic map", "Depth camera", "Not the focus", "RGB-D camera, processor", "Not stated"],
         ["DeepNAVI [7]", "Smartphone camera", "Yes", "Yes", "Movement reported", "None", "Not stated"],
         ["Proposed system", "Laptop webcam", "Yes, 7 categories", "Pinhole estimate", "Box growth ≥ 1.3× in 1.2 s", "None", "English, Hindi, Punjabi"],
     ], [3.2, 2.6, 2.2, 2.2, 2.4, 2.2, 1.8]),

    ("h2", "2.13 Research Gap"),
    ("p", "The gap is not detection accuracy, which pretrained models already provide, but the policy layer "
          "between detection and speech. A practical aid must decide which of several objects to mention, avoid "
          "repeating itself, yet re-warn immediately when a known hazard comes closer or starts to approach, and "
          "let an urgent warning cut off a less important sentence. It must also do so offline, on cheap "
          "hardware and in the user's language. The surveyed works address parts of this, but none describes a "
          "complete, configurable and tested policy of this kind."),

    ("h2", "2.14 How the Proposed System Differs"),
    ("bullets", [
        "A priority score adds fixed bonuses for nearness (+30 or +15), being straight ahead (+10) and approaching "
        "(+25) to a per-category base value, so a near vehicle always outranks a distant chair.",
        "A cooldown keyed on category and direction suppresses repeats, but is overridden when the proximity band "
        "rises or the object starts approaching.",
        "Urgent warnings are spoken faster, preceded by a beep, and interrupt current speech through the Windows "
        "SAPI purge flag.",
        "All behaviour is configured in one YAML file whose keys, types and ranges are validated at start-up.",
        "Phrases exist in English, Hindi and Punjabi, and the system runs offline on a laptop CPU.",
    ]),

    # =====================================================================
    ("chapter", 3, "ABOUT THE DOMAIN"),
    ("p", "This chapter explains the concepts and tools on which the system depends: assistive technology for "
          "visual impairment, single-stage object detection, the YOLOv8n model and its COCO classes, monocular "
          "distance estimation, tracking by detection, speech synthesis on Windows, and the supporting libraries."),

    ("h2", "3.1 Assistive Technology for Visual Impairment"),
    ("p", "An electronic travel aid senses the environment and presents the result through a remaining sense, "
          "usually hearing or touch. Good aids share three properties: they report the hazard early enough to "
          "act, they report only what matters, and they do not hide sounds such as traffic that the user relies "
          "on [3]. Spoken output can carry rich information but takes time to deliver, so the length and frequency "
          "of messages must be controlled. This trade-off drives the cooldown and two-hazard limit in the alert "
          "manager."),

    ("h2", "3.2 Object Detection and the YOLO Family"),
    ("p", "Object detection finds every instance of known classes in an image and returns, for each one, a "
          "bounding box, a class label and a confidence score. Earlier two-stage methods first proposed candidate "
          "regions and then classified them. YOLO instead divides the image into a grid and predicts boxes and "
          "class probabilities for all cells in one network pass, which made detection fast enough for video [8]. "
          "Overlapping predictions of the same object are merged by non-maximum suppression (NMS), which keeps "
          "the most confident box and removes others whose intersection over union (IoU) with it exceeds a "
          "threshold. In this system the confidence threshold is `model.confidence = 0.45` and the NMS threshold "
          "is `model.iou = 0.5`. Figure 3.1 illustrates the single-pass idea."),
    ("figure", "diagram", "Image generation prompt",
     "Left-to-right flow of four boxes joined by arrows. Box 1 'Input frame (letterboxed to 640 x 640)'. Arrow "
     "labelled 'single forward pass'. Box 2 'Backbone + neck (feature maps at three scales)'. Arrow. Box 3 'Detection "
     "head: box coordinates + class scores'. Arrow labelled 'confidence >= 0.45'. Box 4 'Non-maximum suppression (IoU "
     "0.5)'. Arrow down to output box 'Detections: class, confidence, x1 y1 x2 y2'. " + DIAGRAM_STYLE,
     "Single-stage object detection as used by YOLOv8n"),

    ("h2", "3.3 YOLOv8n and the COCO Categories"),
    ("p", "YOLOv8 is the 2023 release of the Ultralytics YOLO models [12]. The suffix n denotes the nano size, the "
          "smallest variant; the weights file in `models/yolov8n.pt` is 6,549,796 bytes and loads with 80 class "
          "names, matching the COCO categories [9]. The nano model was chosen because the system must run on a "
          "laptop CPU at interactive speed; larger variants are more accurate but several times slower. The "
          "Ultralytics library resizes and letterboxes the frame to `model.imgsz` (640 by default) and maps boxes "
          "back to the original frame, which is why the project's own preprocessing step does not resize."),
    ("p", "Only a small subset of the 80 classes matters for walking. The configuration groups COCO class names "
          "into seven mobility categories, each with a base priority, a repeat cooldown and, where meaningful, a "
          "typical real height used for distance estimation. Table 2 lists these values from `config/config.yaml`."),
    ("table", "Mobility categories, mapped COCO classes and alert parameters",
     ["Category", "COCO classes mapped", "Base priority", "Cooldown (s)", "Typical height (m)"],
     [
         ["vehicle", "car, motorcycle, bus, truck, train", "100", "3.0", "1.5 (bus 3.0, truck 3.0, train 3.8, motorcycle 1.3)"],
         ["bicycle", "bicycle", "80", "3.0", "1.0"],
         ["person", "person", "70", "4.0", "1.7"],
         ["pole", "fire hydrant, stop sign, traffic light", "60", "4.0", "not set"],
         ["chair", "chair", "40", "5.0", "0.9"],
         ["table", "dining table", "40", "5.0", "0.75"],
         ["bag", "backpack, handbag, suitcase", "30", "5.0", "0.5"],
     ], [2.2, 5.0, 2.2, 2.2, 4.8]),

    ("h2", "3.4 Monocular Distance Estimation with the Pinhole Model"),
    ("p", "A single camera does not measure depth, but if the real height of an object is known, its distance "
          "follows from similar triangles. In the pinhole model an object of real height H at distance D produces "
          "an image of height h = f·H/D pixels, where f is the focal length in pixels. The focal length is derived "
          "from the camera's vertical field of view θ and the frame height in pixels as f = (frame height / 2) / "
          "tan(θ/2). Rearranging gives D = H·f/h, which `AlertManager.estimate_distance` implements. Learned "
          "approaches such as DisNet refine this with a trained network [11], but the closed form needs no "
          "training data. Figure 3.2 shows the geometry."),
    ("figure", "diagram", "Image generation prompt",
     "Side view, left to right. At left a small box labelled 'Camera (focal length f pixels)'. Two straight rays "
     "from the camera to the top and bottom of a standing human silhouette at right labelled 'Object of real height "
     "H'. A horizontal dimension line under the rays labelled 'Distance D'. Behind the camera an image plane with a "
     "short vertical segment labelled 'Image height h (pixels)'. An angle arc at the camera labelled 'vertical field "
     "of view θ = 48°'. Formula text below: 'D = H × f / h, f = (frame height / 2) / tan(θ / 2)'. " + DIAGRAM_STYLE,
     "Pinhole-camera geometry used for distance estimation"),
    ("p", "The estimate is only as good as its two assumptions: that the object has its typical height and that "
          "the whole object is visible. The code handles the second assumption by refusing to estimate when the "
          "box touches the top or bottom edge of the frame; the first remains a source of error for tall or short "
          "individuals. The field of view defaults to 48° and must be calibrated per camera with "
          "`scripts/calibrate_fov.py`."),

    ("h2", "3.5 Tracking by Detection"),
    ("p", "Tracking links detections of the same physical object across successive frames. When detections are "
          "frequent and reliable, the overlap of boxes in consecutive frames is enough to link them [10]. IoU "
          "is the area of the intersection of two boxes divided by the area of their union; it is 1 for identical "
          "boxes and 0 for disjoint ones. The project's `SimpleTracker` links a new detection to an existing "
          "track of the same category when their IoU is at least 0.2, and keeps a short history of box areas "
          "for each track. A box whose area grows by a factor of 1.3 or more within 1.2 seconds is treated as an "
          "approaching object."),

    ("h2", "3.6 Speech Synthesis on Windows"),
    ("p", "Text-to-speech (TTS) converts text into audio. Windows provides the Speech API (SAPI) through the COM "
          "object `SAPI.SpVoice`, which can speak asynchronously and accepts a flag that discards any speech in "
          "progress before the new sentence (purge before speak). The cross-platform library pyttsx3 wraps the "
          "same engine on Windows and other engines elsewhere, but its blocking `runAndWait` call cannot stop a "
          "sentence half-way. The project uses SAPI directly on Windows so that urgent warnings can interrupt, and "
          "falls back to pyttsx3 on other systems. Hindi and Punjabi output requires a matching voice to be "
          "installed in Windows."),

    ("h2", "3.7 Supporting Libraries and Tools"),
    ("bullets", [
        "**OpenCV** opens the webcam through the DirectShow back-end, converts colour formats, draws the preview "
        "overlay and reads key presses with `cv2.waitKeyEx`.",
        "**PyTorch** is the inference engine underneath Ultralytics; the CPU build 2.15.0 is used.",
        "**PyYAML** parses `config/config.yaml` with `safe_load`, which does not execute embedded code.",
        "**pywin32** gives Python access to the SAPI COM object; `msvcrt` reads single key presses from the console.",
        "**pytest** runs the automated test suite.",
    ]),

    ("h2", "3.8 Applications"),
    ("bullets", [
        "Indoor orientation in homes, hostels, offices and classrooms, where people, chairs, tables and bags are "
        "the common obstacles.",
        "Supervised outdoor practice near roads, with vehicle and bicycle warnings given the highest priority.",
        "Describing a scene on request (“2 people ahead, chair on the left”) before entering a room.",
        "Teaching and demonstration of computer-vision pipelines in assistive-technology courses.",
    ]),

    ("h2", "3.9 Challenges"),
    ("bullets", [
        "COCO lacks stairs, kerbs, potholes and doors, which are among the most dangerous obstacles.",
        "A single camera gives only an estimated distance, sensitive to calibration and object size.",
        "Speech is slow compared with vision; too many messages overwhelm the user.",
        "Lighting, motion blur and camera placement affect detection reliability.",
        "Laptop-based prototypes are not yet wearable and depend on battery life.",
    ]),

    # =====================================================================
    ("chapter", 4, "METHODOLOGY"),
    ("h2", "4.1 Methodology Overview"),
    ("p", "The team followed an incremental method. Each subsystem (camera, detector, speech) was first proven in "
          "isolation with a validation script, then the pure decision logic (alert selection, tracking, phrases, "
          "configuration) was written with tests, and finally the modules were joined in the session loop of "
          "`main.py`. Design decisions were kept in configuration rather than code wherever possible, so that "
          "tuning after field observation would not need code changes."),

    ("h2", "4.2 Existing System"),
    ("p", "The existing practice for most users is the white cane, sometimes with a sighted guide. Electronic aids "
          "on the market or in research either measure range with ultrasonic or infrared sensors and beep or "
          "vibrate in proportion to distance, or use a camera with an object recogniser that names whatever it "
          "sees [2], [4]. Their main limitations are:"),
    ("bullets", [
        "Range-based aids do not say what the obstacle is, so a wall and an approaching cyclist sound alike.",
        "Recognition-based applications often describe every object, repeatedly, without ranking by danger.",
        "Depth-camera systems need extra hardware [6]; cloud-based recognisers need a network connection.",
        "Output is usually limited to English.",
    ]),

    ("h2", "4.3 Proposed System"),
    ("p", "The proposed system processes webcam frames on the laptop CPU and speaks a ranked selection of hazards. "
          "Its workflow, implemented in `Session.start`, `Session.run` and `Session._run_inference` of `main.py`, "
          "is as follows."),
    ("numbered", [
        "Load and validate `config/config.yaml`; any error is printed and the program exits with code 1.",
        "Create the session log file and start the TTS worker thread; speak “Starting up, please wait”.",
        "Load YOLOv8n and any extra weights; warn about class names in the configuration that no model knows.",
        "Open the camera (DirectShow first, then the default back-end) and run one warm-up inference.",
        "In every loop iteration read a frame; if it is invalid, announce the loss and try to reconnect up to five "
        "times at one-second intervals.",
        "Collect commands from the preview window, mouse and terminal (scan, describe, toggle mode, help, quit).",
        "Run inference when a scan or describe command arrives, or on every N-th frame in continuous mode.",
        "Filter detections to the configured classes, update the tracker, and compute direction, distance, "
        "proximity, approach and priority for each.",
        "Select up to two alerts, one per category and direction, respecting cooldown unless the user pressed the "
        "button or the hazard escalated.",
        "Compose the phrase in the chosen language and queue it for speech; urgent phrases interrupt and are "
        "spoken faster after a beep.",
        "Draw the preview overlay, log metrics every 30 seconds, and on exit log a session summary and speak "
        "“Shutting down”.",
    ]),
    ("p", "Figure 4.1 shows this workflow as a block diagram, and Table 3 lists the technologies used at each stage."),
    ("figure", "diagram", "Image generation prompt",
     "Top-to-bottom block diagram with arrows between consecutive blocks: 'Webcam (640 x 480 requested)' -> "
     "'CameraManager: read frame / reconnect' -> 'Preprocessing: validity check, convert to 3-channel BGR' -> "
     "'DetectionEngine: YOLOv8n (conf 0.45, IoU 0.5, imgsz 640)' -> 'AlertManager: class filter' -> 'SimpleTracker: "
     "IoU match, approach check' -> 'AlertManager: direction, distance, proximity, priority' -> 'Cooldown and "
     "escalation, max 2 alerts' -> 'Phrases: en / hi / pa' -> 'TTSService worker: SAPI or pyttsx3' -> 'Speaker / "
     "earphones'. A side input box 'Controls: keyboard, clicker, foot pedal, mouse' with an arrow into "
     "'AlertManager: class filter' labelled 'scan / describe'. A side box 'config.yaml' with dashed arrows to every "
     "block labelled 'parameters'. " + DIAGRAM_STYLE,
     "Workflow of the proposed system"),
    ("table", "Technologies used in the proposed system",
     ["Stage", "Technology", "Version", "Reason for choice"],
     [
         ["Language", "Python", "3.14.4", "Mature computer-vision and machine-learning libraries"],
         ["Capture and drawing", "opencv-python", "5.0.0.93", "Webcam access with DirectShow, colour conversion, preview window"],
         ["Detection", "ultralytics (YOLOv8n)", "8.3.253", "Pretrained real-time detector, one-line inference API"],
         ["Inference engine", "torch / torchvision", "2.15.0 / 0.29.2", "Required by Ultralytics; CPU build"],
         ["Arrays", "numpy", "2.5.4", "Frame representation and conversions"],
         ["Configuration", "PyYAML", "6.0.3", "Readable configuration with safe loading"],
         ["Speech (Windows)", "pywin32 (SAPI.SpVoice)", "312", "Asynchronous, interruptible speech"],
         ["Speech (fallback)", "pyttsx3", "2.99", "Cross-platform offline speech"],
         ["Testing", "pytest", "9.2.0", "Concise tests, parametrised cases, temporary files"],
     ], [3.0, 4.0, 2.6, 6.8]),

    ("h2", "4.4 Advantages over the Existing System"),
    ("p", "Table 4 compares the proposed system with the two common kinds of existing electronic aid on the points "
          "that matter to a user."),
    ("table", "Comparison of the proposed system with existing aids",
     ["Feature", "Range-sensor aid", "Generic object-recognition app", "Proposed system"],
     [
         ["Names the obstacle", "No", "Yes", "Yes (7 categories)"],
         ["Direction", "Sensor-dependent", "Rarely", "Left, ahead, right (centre band 0.34)"],
         ["Distance", "Measured", "Rarely", "Estimated in metres, or “close” when cut off"],
         ["Approach warning", "No", "No", "Yes, with re-announcement during cooldown"],
         ["Repeat control", "Continuous beeping", "Often none", "Per-category cooldown 3–5 s with escalation"],
         ["Interrupts for urgent hazards", "Not applicable", "Rarely", "Yes, beep and faster speech"],
         ["Works offline", "Yes", "Often needs network", "Yes"],
         ["Languages", "Not applicable", "Mostly English", "English, Hindi, Punjabi phrase tables"],
         ["Extra hardware", "Sensor unit", "Phone", "None beyond laptop and webcam"],
     ], [3.8, 3.4, 4.0, 5.2]),

    ("h2", "4.5 Step-by-Step Execution Plan"),
    ("p", "The project was executed in the phases listed in Table 5. Each phase ended with a check that could be "
          "repeated, either a validation script or a group of tests."),
    ("table", "Step-by-step execution plan",
     ["Phase", "Activities", "Deliverable", "Check"],
     [
         ["1. Requirements", "Survey of aids, choice of categories and controls", "Requirement list (Chapter 6)", "Guide review"],
         ["2. Environment", "Python, OpenCV, Ultralytics, pywin32 setup", "requirements.txt", "Imports succeed"],
         ["3. Camera and model", "CameraManager, DetectionEngine", "camera_manager.py, detection_engine.py", "scripts/validate_camera.py"],
         ["4. Speech", "TTSService with SAPI and pyttsx3", "tts_service.py", "scripts/validate_tts.py"],
         ["5. Alert logic", "Filtering, direction, distance, priority, cooldown", "alert_manager.py", "test_alert_manager.py, test_direction_and_proximity.py"],
         ["6. Tracking", "IoU tracker, approach detection, escalation", "tracker.py", "test_tracker.py"],
         ["7. Language and phrases", "en / hi / pa tables, scene summary", "phrases.py", "test_phrases.py"],
         ["8. Configuration", "Typed loading and validation", "config_manager.py, config.yaml", "test_config_*.py"],
         ["9. Integration", "Session loop, controls, preview, logging", "main.py, controls.py, ui.py, logger.py", "Manual runs, session logs"],
         ["10. Measurement", "Latency, throughput, calibration", "benchmark.py, calibrate_fov.py", "Chapter 10 results"],
     ], [3.0, 5.0, 4.4, 4.0]),

    ("h2", "4.6 Feasibility Study"),
    ("h3", "4.6.1 Technical Feasibility"),
    ("p", "All components are mature open-source libraries. The measurements in Chapter 10 show a median detector "
          "time of 45 ms per frame at 640 pixels on the development laptop's CPU, which is well within the time "
          "a walking user needs to react to a spoken warning. No GPU is required, although `model.device` can be "
          "set to a CUDA device."),
    ("h3", "4.6.2 Economic Feasibility"),
    ("p", "The software uses only free libraries and a freely downloadable pretrained model. The hardware is a "
          "laptop and a webcam that many households already own; a USB presentation clicker or foot pedal, if "
          "wanted, is an inexpensive accessory. There are no cloud or licence fees at run time."),
    ("h3", "4.6.3 Operational Feasibility"),
    ("p", "A blind user needs to learn only a few keys: Space or Enter to scan, D to describe, M to change mode, H "
          "for spoken help and Q to quit. A presentation clicker sends PageDown and PageUp, which the system maps "
          "to scan and describe, so it works as a two-button remote with no extra software. Start-up, failures "
          "and shutdown are announced by voice. Setting up and tuning, however, still needs a sighted helper."),

    ("h2", "4.7 Risk Analysis"),
    ("p", "Table 6 lists the main risks identified, their likelihood and impact, and how the design responds."),
    ("table", "Risk analysis",
     ["Risk", "Likelihood", "Impact", "Mitigation in the system"],
     [
         ["Obstacle not detected (missed person or vehicle)", "Medium", "High", "Confidence 0.45 tunable; describe command for a full scene; system positioned as a supplement to the cane"],
         ["Wrong distance spoken", "High before calibration", "Medium", "calibrate_fov.py; distance suppressed for cut-off boxes; speak_distance can be turned off"],
         ["Too much speech", "Medium", "Medium", "Cooldown, two-alert limit, non-urgent alerts dropped while speech is playing"],
         ["Camera unplugged", "Medium", "High", "Reconnect five times, spoken loss and recovery messages"],
         ["Model file missing or corrupt", "Low", "High", "Exception caught, “Failed to load detection model” spoken, clean exit"],
         ["Typing error in configuration", "Medium", "Medium", "Unknown keys, wrong types and bad ranges rejected with a clear message"],
         ["No Hindi or Punjabi voice installed", "High", "Medium", "Installed voices logged, warning issued, default voice used"],
         ["Slow CPU", "Medium", "Medium", "imgsz 320 or 416 and infer_every_n_frames 2–3"],
     ], [4.6, 2.4, 1.8, 7.6]),

    # =====================================================================
    ("chapter", 5, "DATASET"),
    ("p", "The system does not train a model and ships no image dataset. It relies on the COCO-pretrained YOLOv8n "
          "weights and processes live camera frames. This chapter therefore describes the data the system takes "
          "in, the records it creates while processing, the files it writes, sample records from a measured run, "
          "the data quality problems it handles, and the data used for testing."),

    ("h2", "5.1 Input Data"),
    ("p", "Three kinds of input drive the system. Table 7 summarises them."),
    ("table", "Inputs consumed by the system",
     ["Input", "Source", "Format", "Notes"],
     [
         ["Video frames", "Webcam at camera.device_index 0", "BGR uint8 array, 640 × 480 requested", "The team's log of 10 Nov 2026 shows the camera ignored the request and delivered 1280 × 720"],
         ["Model weights", "models/yolov8n.pt", "PyTorch weights, 6,549,796 bytes, 80 classes", "Downloaded once by Ultralytics if missing; optional extra_weights list"],
         ["Configuration", "config/config.yaml", "YAML, six sections", "camera, model, alerts, tts, logging, interaction"],
         ["User commands", "Keyboard, mouse, clicker, foot pedal", "Key codes", "Mapped to scan, describe, toggle_mode, help, quit"],
     ], [3.0, 3.8, 4.0, 5.6]),

    ("h2", "5.2 Processed Data"),
    ("p", "Each inference turns a frame into a list of `Detection` records, and the alert manager turns relevant "
          "detections into `Alert` records. Both are Python dataclasses. Table 8 lists their fields and derived "
          "values."),
    ("table", "Fields of the Detection and Alert records",
     ["Record", "Field", "Type", "Meaning"],
     [
         ["Detection", "class_name", "str", "Model class name, e.g. “bus”"],
         ["Detection", "confidence", "float", "Detector score in 0–1"],
         ["Detection", "x1, y1, x2, y2", "int", "Box corners in pixels, clamped to the frame"],
         ["Detection", "frame_w, frame_h", "int", "Size of the frame the box refers to"],
         ["Detection (derived)", "center_x_norm, box_area_norm, box_height", "float / int", "Used for direction, proximity and distance"],
         ["Alert", "class_name", "str", "Mobility category, e.g. “vehicle”"],
         ["Alert", "direction, proximity", "str", "left / center / right; near / medium / far"],
         ["Alert", "distance_m", "float or None", "Pinhole estimate, None if unknown or box cut off"],
         ["Alert", "approaching, track_id", "bool, int", "From SimpleTracker"],
         ["Alert", "priority, confidence", "float", "Ranking score and detector score"],
         ["Alert (derived)", "urgent", "bool", "True if proximity is near or the object is approaching"],
     ], [3.4, 4.6, 2.6, 5.8]),

    ("h2", "5.3 Output Files"),
    ("bullets", [
        "**Session logs:** each run writes `logs/session_YYYYMMDD_HHMMSS.log` with start-up steps, installed "
        "voices, selected alerts, spoken phrases, metrics every 30 seconds and a session summary. Only the newest "
        "20 logs are kept (`logging.max_session_logs`).",
        "**Spoken output:** the composed phrase for each announcement; it is also shown in the preview's status "
        "banner.",
        "**Custom weights (optional):** `scripts/train_custom.py` writes training runs under `runs/` and copies the "
        "best weights to `models/custom_<name>.pt`.",
    ]),

    ("h2", "5.4 Sample Records"),
    ("p", "The project folder contains no sample images, so the team used the two test images bundled with the "
          "Ultralytics package (`bus.jpg`, 810 × 1080, and `zidane.jpg`, 1280 × 720) to exercise the real "
          "pipeline. Table 9 shows the alert records produced for `bus.jpg` at the shipped settings. The distances "
          "are computed with the default 48° field of view, which was not calibrated for the camera that took "
          "the photograph, so they illustrate the calculation rather than measure accuracy."),
    ("table", "Alert records produced for bus.jpg (imgsz 640, confidence 0.45)",
     ["Category", "Direction", "Distance (m)", "Proximity", "Priority", "Confidence", "Box area fraction"],
     [
         ["vehicle (bus)", "center", "6.92", "far", "110", "0.87", "0.470"],
         ["person", "center", "4.56", "far", "80", "0.83", "0.064"],
         ["person", "left", "4.09", "far", "70", "0.87", "0.113"],
         ["person", "right", "4.25", "far", "70", "0.85", "0.078"],
     ], [2.8, 2.2, 2.4, 2.2, 1.8, 2.2, 2.8]),
    ("p", "The bus covers 47% of the frame, which the area rule alone would call near, yet the distance rule "
          "places it beyond 3.5 m because a bus is assumed to be 3.0 m tall. This shows why the code prefers the "
          "distance estimate when one exists. The spoken result for a button press was “vehicle ahead, 7 meters. "
          "person ahead, 5 meters”."),

    ("h2", "5.5 Data Quality Issues Handled"),
    ("p", "Table 10 lists the data problems the code anticipates and how each is handled."),
    ("table", "Data quality issues and their handling",
     ["Issue", "Where handled", "Handling"],
     [
         ["Frame missing or empty", "preprocessing.is_valid_frame", "Frame rejected; camera reconnect started"],
         ["Grey-scale or 4-channel frame", "preprocessing.to_bgr", "Converted to 3-channel BGR uint8, made contiguous"],
         ["Box extends outside the frame", "detection_engine.parse_boxes", "Coordinates clamped to 0…width and 0…height"],
         ["Object cut off at top or bottom", "Detection.touches_vertical_edge (3 px margin)", "No distance; proximity from box area instead"],
         ["Unknown class id", "parse_boxes", "Class id kept as text, later dropped by class filter"],
         ["Camera ignores requested size", "CameraManager.open", "Warning logged; actual size used for geometry"],
         ["Configuration typo or bad value", "config_manager._build and _validate", "ConfigError with key name and valid options"],
         ["Duplicate objects in one category and direction", "AlertManager.select_alerts", "Only the highest-priority one is announced"],
     ], [4.4, 5.2, 6.8]),

    ("h2", "5.6 Privacy and Ethical Considerations"),
    ("p", "Frames are processed in memory and are never written to disk or sent over a network; the logs contain "
          "only class names, directions, distances, scores and spoken text. This matters because the camera "
          "inevitably captures bystanders. The system must not be presented as a replacement for the cane or a "
          "guide: it can miss obstacles, its distances are estimates, and COCO does not cover stairs or kerbs. "
          "Any trial with visually impaired participants would need informed consent, a sighted observer and "
          "approval under the college's ethics procedure."),

    ("h2", "5.7 Data Used for Testing"),
    ("bullets", [
        "**Unit tests:** synthetic `Detection` objects with chosen box coordinates (for example a 640 × 480 frame "
        "with a box from (300, 0) to (340, 400)), fake YOLO box objects, blank NumPy frames, temporary YAML files "
        "and a fake speech engine. No camera, model or audio is needed.",
        "**Pipeline measurements:** the Ultralytics sample images `bus.jpg` and `zidane.jpg`.",
        "**Approach and session runs:** a 100-frame video, `report_build/bus_zoom.mp4`, generated by zooming "
        "steadily into `bus.jpg` from 1.0× to 1.6×, which imitates walking towards a bus.",
        "**Not yet used:** a labelled dataset of mobility scenes with measured distances, which would be needed to "
        "report detection accuracy and distance error.",
    ]),
]
