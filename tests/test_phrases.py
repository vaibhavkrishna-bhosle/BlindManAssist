from blind_assist.phrases import (
    PHRASES,
    build_phrase,
    build_scene_summary,
    format_distance,
    system_phrase,
)


def test_distance_and_approaching_are_included():
    assert build_phrase("vehicle", "right", "near", distance_m=1.2, approaching=True) == (
        "vehicle on the right, 1 meter, close, approaching"
    )


def test_distance_rounding():
    assert format_distance(0.2) == "0.5 meters"
    assert format_distance(2.3) == "2.5 meters"
    assert format_distance(4.4) == "4 meters"


def test_hindi_and_punjabi_phrases():
    assert build_phrase("person", "center", "near", lang="hi") == "व्यक्ति सामने, पास में"
    assert build_phrase("chair", "left", "far", lang="pa") == "ਕੁਰਸੀ ਖੱਬੇ ਪਾਸੇ"


def test_every_language_has_every_system_phrase():
    keys = set(PHRASES["en"]["system"])
    for lang, table in PHRASES.items():
        assert set(table["system"]) == keys, lang
        assert set(table["categories"]) == set(PHRASES["en"]["categories"]), lang


def test_unknown_language_falls_back_to_english():
    assert system_phrase("no_obstacles", "xx") == "No obstacles detected"


def test_scene_summary_groups_and_pluralises():
    items = [("person", "center"), ("person", "center"), ("chair", "left"), ("bag", "right")]
    assert build_scene_summary(items) == "2 people ahead, chair on the left, bag on the right"


def test_scene_summary_empty():
    assert build_scene_summary([]) == "Nothing recognised in view"
