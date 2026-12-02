from blind_assist.detection_engine import Detection
from blind_assist.tracker import SimpleTracker, iou


def det(x1, y1, x2, y2, name="person"):
    return Detection(name, 0.9, x1, y1, x2, y2, 640, 480)


def test_iou():
    assert iou(det(0, 0, 10, 10), det(0, 0, 10, 10)) == 1.0
    assert iou(det(0, 0, 10, 10), det(20, 20, 30, 30)) == 0.0


def test_same_object_keeps_track_id():
    t = SimpleTracker()
    a = t.update([("person", det(100, 100, 200, 300))], now=0.0)[0]
    b = t.update([("person", det(105, 100, 205, 300))], now=0.1)[0]
    assert a.track_id == b.track_id


def test_different_category_gets_new_track():
    t = SimpleTracker()
    a = t.update([("person", det(100, 100, 200, 300))], now=0.0)[0]
    b = t.update([("chair", det(100, 100, 200, 300))], now=0.1)[0]
    assert a.track_id != b.track_id


def test_track_expires_after_ttl():
    t = SimpleTracker(ttl_sec=1.0)
    a = t.update([("person", det(100, 100, 200, 300))], now=0.0)[0]
    b = t.update([("person", det(100, 100, 200, 300))], now=2.0)[0]
    assert a.track_id != b.track_id


def test_growth_needs_minimum_time_span():
    t = SimpleTracker(approach_ratio=1.3, min_span_sec=0.3)
    t.update([("person", det(300, 200, 340, 260))], now=0.0)
    tr = t.update([("person", det(290, 190, 350, 270))], now=0.1)[0]
    assert not t.is_approaching(tr, now=0.1)  # grew, but too quickly to trust
    tr = t.update([("person", det(285, 185, 355, 275))], now=0.5)[0]
    assert t.is_approaching(tr, now=0.5)
