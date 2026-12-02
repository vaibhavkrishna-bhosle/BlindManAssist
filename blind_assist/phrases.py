"""Spoken phrase templates in English, Hindi and Punjabi.

Pure functions only - no audio - so everything here is unit-testable. Hindi
and Punjabi need a matching Windows voice installed (Settings > Time &
language > Speech > Add voices); otherwise the default voice is used.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

PHRASES: Dict[str, Dict[str, object]] = {
    "en": {
        "categories": {
            "person": "person", "chair": "chair", "table": "table", "bicycle": "bicycle",
            "vehicle": "vehicle", "bag": "bag", "pole": "pole", "stairs": "stairs",
            "door": "door", "pothole": "pothole", "curb": "curb",
        },
        "plurals": {"person": "people", "stairs": "stairs", "bus": "buses"},
        "directions": {"center": "ahead", "left": "on the left", "right": "on the right"},
        "close": "close",
        "approaching": "approaching",
        "meters": "{n} meters",
        "meter_one": "1 meter",
        "count": "{n} {name}",
        "system": {
            "starting": "Starting up, please wait",
            "ready_button": "Ready. Press space to scan",
            "ready_continuous": "Ready. Scanning",
            "no_obstacles": "No obstacles detected",
            "nothing_in_view": "Nothing recognised in view",
            "model_failed": "Failed to load detection model",
            "camera_failed": "Camera not available. Please check the camera and restart",
            "camera_lost": "Camera disconnected, trying to reconnect",
            "camera_back": "Camera reconnected",
            "mode_button": "Button mode",
            "mode_continuous": "Continuous mode",
            "shutting_down": "Shutting down",
            "help": "Space or Enter: scan. D: describe everything. M: switch mode. H: help. Q: quit",
            "error": "Detection error",
        },
    },
    "hi": {
        "categories": {
            "person": "व्यक्ति", "chair": "कुर्सी", "table": "मेज़", "bicycle": "साइकिल",
            "vehicle": "वाहन", "bag": "बैग", "pole": "खंभा", "stairs": "सीढ़ियाँ",
            "door": "दरवाज़ा", "pothole": "गड्ढा", "curb": "किनारा",
        },
        "plurals": {},
        "directions": {"center": "सामने", "left": "बाईं ओर", "right": "दाईं ओर"},
        "close": "पास में",
        "approaching": "पास आ रहा है",
        "meters": "{n} मीटर",
        "meter_one": "1 मीटर",
        "count": "{n} {name}",
        "system": {
            "starting": "शुरू हो रहा है, कृपया प्रतीक्षा करें",
            "ready_button": "तैयार। स्कैन करने के लिए स्पेस दबाएँ",
            "ready_continuous": "तैयार। स्कैन जारी है",
            "no_obstacles": "कोई बाधा नहीं मिली",
            "nothing_in_view": "सामने कुछ पहचाना नहीं गया",
            "model_failed": "डिटेक्शन मॉडल लोड नहीं हुआ",
            "camera_failed": "कैमरा उपलब्ध नहीं है। कृपया कैमरा जाँचें और फिर से शुरू करें",
            "camera_lost": "कैमरा कट गया, दोबारा जोड़ने की कोशिश हो रही है",
            "camera_back": "कैमरा फिर से जुड़ गया",
            "mode_button": "बटन मोड",
            "mode_continuous": "लगातार मोड",
            "shutting_down": "बंद हो रहा है",
            "help": "स्पेस या एंटर: स्कैन। डी: सब कुछ बताएँ। एम: मोड बदलें। एच: मदद। क्यू: बंद करें",
            "error": "पहचान में त्रुटि",
        },
    },
    "pa": {
        "categories": {
            "person": "ਵਿਅਕਤੀ", "chair": "ਕੁਰਸੀ", "table": "ਮੇਜ਼", "bicycle": "ਸਾਈਕਲ",
            "vehicle": "ਵਾਹਨ", "bag": "ਬੈਗ", "pole": "ਖੰਭਾ", "stairs": "ਪੌੜੀਆਂ",
            "door": "ਦਰਵਾਜ਼ਾ", "pothole": "ਟੋਆ", "curb": "ਕਿਨਾਰਾ",
        },
        "plurals": {},
        "directions": {"center": "ਸਾਹਮਣੇ", "left": "ਖੱਬੇ ਪਾਸੇ", "right": "ਸੱਜੇ ਪਾਸੇ"},
        "close": "ਨੇੜੇ",
        "approaching": "ਨੇੜੇ ਆ ਰਿਹਾ ਹੈ",
        "meters": "{n} ਮੀਟਰ",
        "meter_one": "1 ਮੀਟਰ",
        "count": "{n} {name}",
        "system": {
            "starting": "ਸ਼ੁਰੂ ਹੋ ਰਿਹਾ ਹੈ, ਕਿਰਪਾ ਕਰਕੇ ਉਡੀਕ ਕਰੋ",
            "ready_button": "ਤਿਆਰ। ਸਕੈਨ ਕਰਨ ਲਈ ਸਪੇਸ ਦਬਾਓ",
            "ready_continuous": "ਤਿਆਰ। ਸਕੈਨ ਜਾਰੀ ਹੈ",
            "no_obstacles": "ਕੋਈ ਰੁਕਾਵਟ ਨਹੀਂ ਮਿਲੀ",
            "nothing_in_view": "ਸਾਹਮਣੇ ਕੁਝ ਪਛਾਣਿਆ ਨਹੀਂ ਗਿਆ",
            "model_failed": "ਡਿਟੈਕਸ਼ਨ ਮਾਡਲ ਲੋਡ ਨਹੀਂ ਹੋਇਆ",
            "camera_failed": "ਕੈਮਰਾ ਉਪਲਬਧ ਨਹੀਂ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਕੈਮਰਾ ਜਾਂਚੋ ਅਤੇ ਦੁਬਾਰਾ ਸ਼ੁਰੂ ਕਰੋ",
            "camera_lost": "ਕੈਮਰਾ ਕੱਟਿਆ ਗਿਆ, ਦੁਬਾਰਾ ਜੋੜਨ ਦੀ ਕੋਸ਼ਿਸ਼ ਹੋ ਰਹੀ ਹੈ",
            "camera_back": "ਕੈਮਰਾ ਦੁਬਾਰਾ ਜੁੜ ਗਿਆ",
            "mode_button": "ਬਟਨ ਮੋਡ",
            "mode_continuous": "ਲਗਾਤਾਰ ਮੋਡ",
            "shutting_down": "ਬੰਦ ਹੋ ਰਿਹਾ ਹੈ",
            "help": "ਸਪੇਸ ਜਾਂ ਐਂਟਰ: ਸਕੈਨ। ਡੀ: ਸਭ ਕੁਝ ਦੱਸੋ। ਐਮ: ਮੋਡ ਬਦਲੋ। ਐਚ: ਮਦਦ। ਕਿਊ: ਬੰਦ ਕਰੋ",
            "error": "ਪਛਾਣ ਵਿੱਚ ਗਲਤੀ",
        },
    },
}

# words a voice for each language is likely to have in its name/description
VOICE_HINTS = {"en": ["English"], "hi": ["Hindi", "hi-IN"], "pa": ["Punjabi", "pa-IN", "Gurmukhi"]}


def _table(lang: str) -> Dict[str, object]:
    return PHRASES.get(lang, PHRASES["en"])


def category_name(category: str, lang: str = "en") -> str:
    return _table(lang)["categories"].get(category, category.replace("_", " "))  # type: ignore[union-attr]


def system_phrase(key: str, lang: str = "en") -> str:
    table = _table(lang)["system"]
    return table.get(key) or PHRASES["en"]["system"][key]  # type: ignore[index,union-attr]


def format_distance(distance_m: float, lang: str = "en") -> str:
    t = _table(lang)
    # speak whole meters from 3 m up, half-meter steps below
    if distance_m >= 3:
        n = f"{round(distance_m):.0f}"
    else:
        n = f"{max(0.5, round(distance_m * 2) / 2):g}"
    if n == "1":
        return t["meter_one"]  # type: ignore[return-value]
    return t["meters"].format(n=n)  # type: ignore[union-attr]


def build_phrase(
    class_name: str,
    direction: str,
    proximity: str,
    distance_m: Optional[float] = None,
    approaching: bool = False,
    lang: str = "en",
) -> str:
    """e.g. "vehicle on the right, 2 meters, close, approaching"."""
    t = _table(lang)
    direction_phrase = t["directions"].get(direction, direction)  # type: ignore[union-attr]
    parts = [f"{category_name(class_name, lang)} {direction_phrase}"]
    if distance_m is not None:
        parts.append(format_distance(distance_m, lang))
    if proximity == "near":
        parts.append(t["close"])  # type: ignore[arg-type]
    if approaching:
        parts.append(t["approaching"])  # type: ignore[arg-type]
    return ", ".join(parts)


def _count_name(category: str, n: int, lang: str) -> str:
    name = category_name(category, lang)
    if n > 1 and lang == "en":
        plurals = PHRASES["en"]["plurals"]
        name = plurals.get(category) or (name if name.endswith("s") else name + "s")  # type: ignore[union-attr]
    return _table(lang)["count"].format(n=n, name=name)  # type: ignore[union-attr]


def build_scene_summary(items: Iterable[Tuple[str, str]], lang: str = "en") -> str:
    """Summarises (category, direction) pairs: "2 people ahead, chair on the left"."""
    order = ["center", "left", "right"]
    groups: Dict[Tuple[str, str], int] = {}
    for category, direction in items:
        groups[(category, direction)] = groups.get((category, direction), 0) + 1
    if not groups:
        return system_phrase("nothing_in_view", lang)
    t = _table(lang)
    parts: List[str] = []
    for (category, direction), n in sorted(groups.items(), key=lambda kv: (order.index(kv[0][1]) if kv[0][1] in order else 9, -kv[1])):
        name = _count_name(category, n, lang) if n > 1 else category_name(category, lang)
        parts.append(f"{name} {t['directions'].get(direction, direction)}")  # type: ignore[union-attr]
    return ", ".join(parts)
