"""Content data for Project_Report.docx.

EDIT THE PLACEHOLDERS BELOW (one place only), then rebuild:

    report_build\\venv\\Scripts\\python report_build\\build_report.py --pages

The chapter text lives in chapters_1_5.py and chapters_6_10.py; front matter
and references are in this file.
"""

# ---------------------------------------------------------------------------
# PLACEHOLDERS - replace the bracketed strings with the real details
# ---------------------------------------------------------------------------
PLACEHOLDERS = {
    "PROJECT_TITLE": "[PROJECT TITLE]",
    "SHORT_TITLE": "[SHORT TITLE]",
    "STUDENTS": [
        ("[STUDENT NAME 1]", "[USN 1]"),
        ("[STUDENT NAME 2]", "[USN 2]"),
        ("[STUDENT NAME 3]", "[USN 3]"),
        ("[STUDENT NAME 4]", "[USN 4]"),
    ],
    "GUIDE_NAME": "[GUIDE NAME]",
    "SEMESTER": "7th Semester",
    "ACADEMIC_YEAR": "2026-27",
    # fixed details - do not change
    "HOD": "Dr. Dayanand",
    "PRINCIPAL": "Dr. Veena S.",
    "COORDINATOR": "Prof. Guru Prasad",
    "PLACE": "BIDAR",
    "DATE": "____________________",
}

_P = PLACEHOLDERS

ACKNOWLEDGEMENT = [
    f"We express our sincere gratitude to {_P['PRINCIPAL']}, Principal, Guru Nanak Dev Engineering College, "
    f"Bidar, for providing the facilities and the academic environment in which this project was carried out. "
    f"We are thankful to {_P['HOD']}, Head of the Department of Computer Science and Engineering, for his "
    f"encouragement and for allowing us to take up a project that combines computer vision with assistive "
    f"technology.",
    f"We are deeply indebted to our guide, {_P['GUIDE_NAME']}, for steady guidance at every stage, from choosing "
    f"the problem to reviewing the code and this report, and for pressing us to measure what the system really "
    f"does rather than assume it. We also thank {_P['COORDINATOR']}, Project Coordinator, for organising the "
    f"reviews and keeping the work on schedule, and the teaching and technical staff of the department and our "
    f"families for their support throughout the project.",
]

ABSTRACT = [
    "People who are blind or have low vision depend on a white cane or a guide for mobility, and neither tells "
    "them what an obstacle is, where it lies or whether it is moving towards them. Commercial electronic aids "
    "that do this are costly and often need special hardware, so a low-cost, offline aid that turns a camera "
    "view into short spoken directions would help a large number of users.",
    "This project implements such an aid as a Python application that runs on an ordinary Windows laptop with a "
    "webcam. Each frame is checked and normalised, objects are detected with the COCO-pretrained YOLOv8n model, "
    "and the detections are mapped to seven mobility categories (person, vehicle, bicycle, pole, chair, table and "
    "bag). An alert manager estimates direction from the box centre, distance from a pinhole-camera model, "
    "approach from box growth across an IoU tracker, and ranks hazards by priority. A cooldown suppresses "
    "repeats unless a hazard becomes more dangerous. Phrases such as “vehicle on the right, close, "
    "approaching” are spoken in English, Hindi or Punjabi through an interruptible text-to-speech worker. "
    "The user works in an on-demand button mode or a continuous scanning mode using the keyboard, a "
    "presentation clicker or a foot pedal, and all thresholds are set in a validated YAML file.",
    "All 73 automated tests pass. On an AMD Ryzen 9 5900HS CPU the detector took a median of 45 ms per frame at "
    "640-pixel input (21.1 frames per second end to end), falling to 20 ms (44.2 frames per second) at 320 "
    "pixels. In a simulated approach the system flagged a bus as approaching once its box had grown 1.49 times "
    "in 0.8 s. Distance accuracy and field use with blind participants have not yet been measured. Future work "
    "includes custom weights for stairs, doors and potholes, distance calibration, and porting to wearable "
    "edge hardware.",
]

KEYWORDS = ("assistive technology, visual impairment, object detection, YOLOv8, monocular distance estimation, "
            "IoU tracking, text-to-speech, obstacle alerting")


def declaration(ph):
    names = ", ".join(f"{n} ({u})" for n, u in ph["STUDENTS"][:-1]) + \
        f" and {ph['STUDENTS'][-1][0]} ({ph['STUDENTS'][-1][1]})"
    return [
        f"We, {names}, students of the {ph['SEMESTER']} B.E. in Computer Science and Engineering, Guru Nanak "
        f"Dev Engineering College, Bidar, hereby declare that the project work entitled “{ph['PROJECT_TITLE']}"
        f"” has been carried out by us under the guidance of {ph['GUIDE_NAME']}, Department of Computer "
        f"Science and Engineering, and is submitted in partial fulfilment of the requirements for the award of "
        f"the degree of Bachelor of Engineering in Computer Science and Engineering of Visvesvaraya Technological "
        f"University, Belagavi, during the academic year {ph['ACADEMIC_YEAR']}.",
        "We further declare that the work reported here is our own, that the results presented were obtained by "
        "running the system described, and that this report has not been submitted, in part or in full, to any "
        "other university or institution for the award of any degree or diploma.",
    ]


REFERENCES = [
    "R. R. A. Bourne et al., “Trends in prevalence of blindness and distance and near vision impairment over "
    "30 years: an analysis for the Global Burden of Disease Study,” *The Lancet Global Health*, vol. 9, no. 2, "
    "pp. e130–e143, 2021.",
    "W. Elmannai and K. Elleithy, “Sensor-based assistive devices for visually-impaired people: Current status, "
    "challenges, and future directions,” *Sensors*, vol. 17, no. 3, Art. no. 565, 2017, "
    "doi: 10.3390/s17030565.",
    "R. Tapu, B. Mocanu, and T. Zaharia, “Wearable assistive devices for visually impaired: A state of the art "
    "survey,” *Pattern Recognition Letters*, vol. 137, pp. 37–52, 2020, doi: 10.1016/j.patrec.2018.10.031.",
    "B. Kuriakose, R. Shrestha, and F. E. Sandnes, “Tools and technologies for blind and visually impaired "
    "navigation support: A review,” *IETE Technical Review*, vol. 39, no. 1, pp. 3–18, 2022, "
    "doi: 10.1080/02564602.2020.1819893.",
    "B. Mocanu, R. Tapu, and T. Zaharia, “When ultrasonic sensors and computer vision join forces for efficient "
    "obstacle detection and recognition,” *Sensors*, vol. 16, no. 11, Art. no. 1807, 2016, "
    "doi: 10.3390/s16111807.",
    "Y. Lin, K. Wang, W. Yi, and S. Lian, “Deep learning based wearable assistive system for visually impaired "
    "people,” in *Proc. IEEE/CVF Int. Conf. Computer Vision Workshops (ICCVW)*, Seoul, Korea, 2019, "
    "pp. 2549–2557, doi: 10.1109/ICCVW.2019.00312.",
    "B. Kuriakose, R. Shrestha, and F. E. Sandnes, “DeepNAVI: A deep learning based smartphone navigation "
    "assistant for people with visual impairments,” *Expert Systems with Applications*, vol. 212, "
    "Art. no. 118720, 2023, doi: 10.1016/j.eswa.2022.118720.",
    "J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, “You only look once: Unified, real-time object "
    "detection,” in *Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR)*, Las Vegas, NV, USA, "
    "2016, pp. 779–788, doi: 10.1109/CVPR.2016.91.",
    "T.-Y. Lin, M. Maire, S. Belongie, J. Hays, P. Perona, D. Ramanan, P. Dollár, and C. L. Zitnick, "
    "“Microsoft COCO: Common objects in context,” in *Computer Vision – ECCV 2014*, Lecture Notes in "
    "Computer Science, vol. 8693. Cham, Switzerland: Springer, 2014, pp. 740–755, "
    "doi: 10.1007/978-3-319-10602-1_48.",
    "E. Bochinski, V. Eiselein, and T. Sikora, “High-speed tracking-by-detection without using image "
    "information,” in *Proc. IEEE Int. Conf. Advanced Video and Signal Based Surveillance (AVSS)*, Lecce, "
    "Italy, 2017, pp. 1–6.",
    "M. A. Haseeb, J. Guan, D. Ristić-Durrant, and A. Gräser, “DisNet: A novel method for distance "
    "estimation from monocular camera,” in *Proc. 10th Workshop on Planning, Perception and Navigation for "
    "Intelligent Vehicles (PPNIV), IEEE/RSJ IROS*, Madrid, Spain, 2018.",
    "G. Jocher, A. Chaurasia, and J. Qiu, “Ultralytics YOLOv8,” version 8.0.0, software, 2023. [Online]. "
    "Available: https://github.com/ultralytics/ultralytics",
]

from chapters_1_5 import BODY_A  # noqa: E402
from chapters_6_10 import BODY_B  # noqa: E402

BODY = BODY_A + BODY_B + [("unnumbered", "REFERENCES"), ("refs", REFERENCES)]
