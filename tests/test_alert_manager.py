from blind_assist.alert_manager import AlertManager
from blind_assist.config_manager import AlertConfig
from blind_assist.detection_engine import Detection


def make_detection(class_name, x1, y1, x2, y2, frame_w=640, frame_h=480, confidence=0.9):
    return Detection(
        class_name=class_name, confidence=confidence,
        x1=x1, y1=y1, x2=x2, y2=y2, frame_w=frame_w, frame_h=frame_h,
    )


def make_manager(time_fn=None):
    cfg = AlertConfig(
        class_map={
            "person": ["person"],
            "vehicle": ["car", "truck"],
        },
        priority_map={"person": 70, "vehicle": 100},
        cooldown_seconds={"person": 4.0, "vehicle": 3.0},
        default_cooldown=4.0,
        center_band=0.34,
        proximity_thresholds={"near": 0.18, "medium": 0.06},
    )
    kwargs = {"time_fn": time_fn} if time_fn else {}
    return AlertManager(cfg, **kwargs)


def test_filter_by_class_drops_non_allowlisted():
    manager = make_manager()
    detections = [
        make_detection("person", 0, 0, 100, 100),
        make_detection("chair", 0, 0, 100, 100),  # not in class_map -> dropped
        make_detection("car", 0, 0, 100, 100),
    ]
    filtered = manager.filter_by_class(detections)
    assert {d.class_name for d in filtered} == {"person", "car"}


def test_select_alert_picks_highest_priority():
    manager = make_manager()
    detections = [
        # center, large box (area frac ~0.22 -> near): priority = 70 (base) + 30 (near) + 10 (center) = 110
        make_detection("person", 250, 0, 390, 480, frame_w=640, frame_h=480),
        # tiny far corner box (area frac ~0.001 -> far): priority = 100 (base) + 0 + 0 = 100
        make_detection("car", 0, 0, 20, 20, frame_w=640, frame_h=480),
    ]
    alert = manager.select_alert(manager.filter_by_class(detections))
    assert alert is not None
    assert alert.class_name == "person"


def test_cooldown_suppresses_repeat_within_window():
    clock = {"t": 0.0}
    manager = make_manager(time_fn=lambda: clock["t"])

    d = make_detection("person", 300, 0, 340, 400, frame_w=640, frame_h=480)
    alert = manager.select_alert(manager.filter_by_class([d]))
    assert alert is not None
    manager.mark_announced(alert)

    # same detection again, well within the 4s cooldown
    clock["t"] = 1.0
    alert_again = manager.select_alert(manager.filter_by_class([d]))
    assert alert_again is None


def test_cooldown_expires_after_window():
    clock = {"t": 0.0}
    manager = make_manager(time_fn=lambda: clock["t"])

    d = make_detection("person", 300, 0, 340, 400, frame_w=640, frame_h=480)
    alert = manager.select_alert(manager.filter_by_class([d]))
    manager.mark_announced(alert)

    clock["t"] = 5.0  # past the 4s person cooldown
    alert_again = manager.select_alert(manager.filter_by_class([d]))
    assert alert_again is not None


def test_select_alert_returns_none_when_all_in_cooldown():
    clock = {"t": 0.0}
    manager = make_manager(time_fn=lambda: clock["t"])

    d = make_detection("person", 300, 0, 340, 400, frame_w=640, frame_h=480)
    alert = manager.select_alert(manager.filter_by_class([d]))
    manager.mark_announced(alert)

    clock["t"] = 1.0
    assert manager.select_alert(manager.filter_by_class([d])) is None


def test_select_alert_bypass_cooldown_ignores_cooldown():
    clock = {"t": 0.0}
    manager = make_manager(time_fn=lambda: clock["t"])

    d = make_detection("person", 300, 0, 340, 400, frame_w=640, frame_h=480)
    alert = manager.select_alert(manager.filter_by_class([d]))
    assert alert is not None
    manager.mark_announced(alert)

    clock["t"] = 1.0
    # Regular select_alert is suppressed by cooldown
    assert manager.select_alert(manager.filter_by_class([d]), bypass_cooldown=False) is None
    # With bypass_cooldown=True (e.g. user clicked button), alert is returned
    bypassed = manager.select_alert(manager.filter_by_class([d]), bypass_cooldown=True)
    assert bypassed is not None
    assert bypassed.class_name == "person"



def test_escalation_to_near_reannounces_during_cooldown():
    clock = {"t": 0.0}
    manager = make_manager(time_fn=lambda: clock["t"])

    far = make_detection("person", 300, 200, 340, 260)  # tiny box, far
    alert = manager.select_alert(manager.filter_by_class([far]))
    assert alert.proximity == "far"
    manager.mark_announced(alert)

    clock["t"] = 1.0  # still inside the 4 s cooldown
    near = make_detection("person", 200, 20, 440, 470)  # big box, near
    again = manager.select_alert(manager.filter_by_class([near]))
    assert again is not None and again.proximity == "near"


def test_approaching_object_is_flagged_and_reannounced():
    clock = {"t": 0.0}
    manager = make_manager(time_fn=lambda: clock["t"])

    def car(half):  # centered box growing over time
        return make_detection("car", 320 - half, 240 - half // 2, 320 + half, 240 + half // 2)

    first = manager.select_alert(manager.filter_by_class([car(30)]))
    assert first is not None and not first.approaching
    manager.mark_announced(first)

    clock["t"] = 0.5
    second = manager.select_alert(manager.filter_by_class([car(40)]))  # area x1.78 -> approaching
    assert second is not None
    assert second.approaching
    assert second.urgent


def test_select_alerts_returns_multiple_distinct_hazards():
    manager = make_manager()
    detections = [
        make_detection("person", 280, 100, 360, 300),  # center
        make_detection("car", 0, 100, 100, 200),  # left
        make_detection("person", 290, 110, 350, 290),  # duplicate center person
    ]
    alerts = manager.select_alerts(manager.filter_by_class(detections), max_alerts=3)
    keys = [(a.class_name, a.direction) for a in alerts]
    assert len(keys) == len(set(keys)) == 2


def test_unknown_class_names_reports_typos():
    manager = make_manager()
    assert manager.unknown_class_names({"person", "car"}) == ["truck"]
