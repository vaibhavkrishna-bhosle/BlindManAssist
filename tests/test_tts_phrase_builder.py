from blind_assist.tts_service import build_phrase


def test_center_far():
    assert build_phrase("person", "center", "far") == "person ahead"


def test_left_medium():
    assert build_phrase("chair", "left", "medium") == "chair on the left"


def test_right_near_adds_close_qualifier():
    assert build_phrase("vehicle", "right", "near") == "vehicle on the right, close"


def test_center_near_adds_close_qualifier():
    assert build_phrase("person", "center", "near") == "person ahead, close"


def test_unknown_direction_falls_back_to_raw_value():
    assert build_phrase("bag", "somewhere", "far") == "bag somewhere"
