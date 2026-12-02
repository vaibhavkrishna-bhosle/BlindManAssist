import pytest

from blind_assist.alert_manager import AlertManager
from blind_assist.config_manager import AlertConfig
from blind_assist.detection_engine import Detection


def make_detection(x1, y1, x2, y2, frame_w=640, frame_h=480, class_name="person", confidence=0.9):
    return Detection(
        class_name=class_name, confidence=confidence,
        x1=x1, y1=y1, x2=x2, y2=y2, frame_w=frame_w, frame_h=frame_h,
    )


@pytest.fixture
def manager():
    cfg = AlertConfig(
        class_map={"person": ["person"]},
        priority_map={"person": 70},
        cooldown_seconds={"person": 4.0},
        default_cooldown=4.0,
        center_band=0.34,  # center = [0.33, 0.67]
        proximity_thresholds={"near": 0.18, "medium": 0.06},
    )
    return AlertManager(cfg)


def test_direction_left(manager):
    d = make_detection(0, 0, 100, 100, frame_w=640)  # center_x_norm = 50/640 ~= 0.078
    assert manager.estimate_direction(d) == "left"


def test_direction_right(manager):
    d = make_detection(550, 0, 640, 100, frame_w=640)  # center_x_norm ~= 0.93
    assert manager.estimate_direction(d) == "right"


def test_direction_center(manager):
    d = make_detection(300, 0, 340, 100, frame_w=640)  # center_x_norm ~= 0.5
    assert manager.estimate_direction(d) == "center"


def test_direction_center_boundary(manager):
    # center_band=0.34 -> center range is [0.33, 0.67]; put center just inside
    frame_w = 1000
    cx = 330  # center_x_norm = 0.33 exactly -> boundary is inclusive of center per estimate_direction (>=/< logic)
    d = make_detection(cx - 5, 0, cx + 5, 100, frame_w=frame_w)
    # 0.33 is not < 0.5 - 0.17, so the boundary itself counts as center
    assert manager.estimate_direction(d) == "center"


def test_proximity_near(manager):
    # box area fraction >= 0.18
    d = make_detection(0, 0, 400, 400, frame_w=640, frame_h=480)  # area=160000/307200=0.52
    assert manager.estimate_proximity(d) == "near"


def test_proximity_medium(manager):
    d = make_detection(0, 0, 150, 150, frame_w=640, frame_h=480)  # area=22500/307200=0.073
    assert manager.estimate_proximity(d) == "medium"


def test_proximity_far(manager):
    d = make_detection(0, 0, 50, 50, frame_w=640, frame_h=480)  # area=2500/307200=0.008
    assert manager.estimate_proximity(d) == "far"


def _distance_manager(fov=48.0):
    cfg = AlertConfig(
        class_map={"person": ["person"]},
        object_heights_m={"person": 1.7},
        distance_thresholds_m={"near": 1.5, "medium": 3.5},
    )
    return AlertManager(cfg, vertical_fov_deg=fov)


def test_distance_pinhole_estimate():
    import math

    m = _distance_manager(fov=48.0)
    focal = 240 / math.tan(math.radians(24))
    # a 1.7 m person 3 m away is 1.7 * focal / 3 px tall
    h = round(1.7 * focal / 3.0)
    d = make_detection(300, 100, 340, 100 + h, frame_w=640, frame_h=480)
    assert m.estimate_distance(d) == pytest.approx(3.0, rel=0.02)


def test_distance_none_when_box_cut_off_by_frame():
    m = _distance_manager()
    d = make_detection(300, 0, 340, 300, frame_w=640, frame_h=480)  # touches top edge
    assert m.estimate_distance(d) is None


def test_distance_none_for_category_without_height(manager):
    d = make_detection(300, 100, 340, 300)
    assert manager.estimate_distance(d) is None


def test_proximity_prefers_distance_over_area():
    m = _distance_manager()
    small = make_detection(300, 100, 340, 300, frame_w=640, frame_h=480)  # far by area
    big = make_detection(0, 10, 600, 470, frame_w=640, frame_h=480)  # near by area
    assert m.estimate_proximity(small, distance_m=1.0) == "near"
    assert m.estimate_proximity(small, distance_m=2.5) == "medium"
    assert m.estimate_proximity(big, distance_m=10.0) == "far"
    assert m.estimate_proximity(big) == "near"  # no distance -> area fallback


def test_class_specific_height_overrides_category():
    cfg = AlertConfig(
        class_map={"vehicle": ["car", "bus"]},
        object_heights_m={"vehicle": 1.5, "bus": 3.0},
    )
    m = AlertManager(cfg, vertical_fov_deg=48.0)
    car = make_detection(300, 100, 400, 300, class_name="car")
    bus = make_detection(300, 100, 400, 300, class_name="bus")
    assert m.estimate_distance(bus) == pytest.approx(2 * m.estimate_distance(car))
