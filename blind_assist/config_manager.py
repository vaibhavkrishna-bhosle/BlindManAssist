"""Loads config/config.yaml into typed, validated dataclasses.

Every problem with the file (missing file, broken YAML, unknown keys, wrong
types, out-of-range values) surfaces as a ConfigError with a readable
message, so the entry point can report it instead of crashing.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Type, TypeVar

import yaml

# Project root = the folder that contains the blind_assist package. Relative
# paths in the config (weights, logs) are resolved against it, so the app works
# no matter which directory it is launched from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"

SUPPORTED_LANGUAGES = ("en", "hi", "pa")
TTS_ENGINES = ("auto", "sapi", "pyttsx3")


class ConfigError(Exception):
    """Raised when the config file is missing required structure or has invalid values."""


@dataclass
class CameraConfig:
    device_index: int = 0
    width: int = 640
    height: int = 480
    reconnect_attempts: int = 5
    reconnect_delay_sec: float = 1.0
    # vertical field of view of the camera, used by the pinhole distance estimate.
    # Calibrate with scripts/calibrate_fov.py for real distances.
    vertical_fov_deg: float = 48.0


@dataclass
class ModelConfig:
    weights_path: str = "models/yolov8n.pt"
    # additional custom-trained YOLO weights (e.g. stairs/door/pothole); detections are merged
    extra_weights: List[str] = field(default_factory=list)
    confidence: float = 0.45
    iou: float = 0.5
    device: str = "cpu"
    imgsz: int = 640
    infer_every_n_frames: int = 1


@dataclass
class AlertConfig:
    class_map: Dict[str, List[str]] = field(default_factory=dict)
    priority_map: Dict[str, int] = field(default_factory=dict)
    cooldown_seconds: Dict[str, float] = field(default_factory=dict)
    default_cooldown: float = 4.0
    center_band: float = 0.34
    proximity_thresholds: Dict[str, float] = field(
        default_factory=lambda: {"near": 0.18, "medium": 0.06}
    )
    # real-world heights (meters) per category for the pinhole distance estimate
    object_heights_m: Dict[str, float] = field(default_factory=dict)
    distance_thresholds_m: Dict[str, float] = field(
        default_factory=lambda: {"near": 1.5, "medium": 3.5}
    )
    max_announcements: int = 2
    # box-area growth over ~1s that counts as "approaching"
    approach_ratio: float = 1.3
    track_ttl_sec: float = 1.5


@dataclass
class TTSConfig:
    engine: str = "auto"  # "auto" | "sapi" | "pyttsx3"
    rate: int = 175
    volume: float = 1.0
    language: str = "en"  # "en" | "hi" | "pa"
    voice: str = ""  # substring of the installed voice name; empty = pick by language
    urgent_rate_boost: int = 30
    earcons: bool = True
    speak_distance: bool = True


@dataclass
class LoggingConfig:
    log_dir: str = "logs"
    level: str = "INFO"
    console: bool = True
    max_session_logs: int = 20
    metrics_interval_sec: float = 30.0


@dataclass
class InteractionConfig:
    mode: str = "button"  # "button" | "continuous"
    feedback_on_empty: bool = True
    console_keys: bool = True  # read trigger keys from the terminal (needed for --no-preview)


@dataclass
class AppConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    alerts: AlertConfig = field(default_factory=AlertConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    interaction: InteractionConfig = field(default_factory=InteractionConfig)


T = TypeVar("T")


def _coerce(section: str, key: str, value: Any, default: Any) -> Any:
    """Light type checking against the dataclass default's type."""
    if isinstance(default, bool):
        if not isinstance(value, bool):
            raise ConfigError(f"{section}.{key} must be true/false, got {value!r}")
        return value
    if isinstance(default, int):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{section}.{key} must be an integer, got {value!r}")
        return value
    if isinstance(default, float):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{section}.{key} must be a number, got {value!r}")
        return float(value)
    if isinstance(default, str):
        if not isinstance(value, str):
            raise ConfigError(f"{section}.{key} must be a string, got {value!r}")
        return value
    if isinstance(default, list):
        if not isinstance(value, list):
            raise ConfigError(f"{section}.{key} must be a list, got {value!r}")
        return value
    if isinstance(default, dict):
        if not isinstance(value, dict):
            raise ConfigError(f"{section}.{key} must be a mapping, got {value!r}")
        return value
    return value


def _build(cls: Type[T], section: str, raw: Any) -> T:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigError(f"'{section}' section must be a mapping")
    defaults = cls()
    known = {f.name for f in dataclasses.fields(cls)}
    unknown = sorted(set(raw) - known)
    if unknown:
        raise ConfigError(
            f"Unknown key(s) in '{section}': {', '.join(unknown)} (valid keys: {', '.join(sorted(known))})"
        )
    values = {
        name: _coerce(section, name, raw[name], getattr(defaults, name)) if name in raw else getattr(defaults, name)
        for name in known
    }
    return cls(**values)


def _validate(cfg: AppConfig) -> None:
    m, a, c, t, i = cfg.model, cfg.alerts, cfg.camera, cfg.tts, cfg.interaction
    if not (0 < m.confidence <= 1):
        raise ConfigError(f"model.confidence must be in (0, 1], got {m.confidence}")
    if not (0 < m.iou <= 1):
        raise ConfigError(f"model.iou must be in (0, 1], got {m.iou}")
    if m.infer_every_n_frames < 1:
        raise ConfigError("model.infer_every_n_frames must be >= 1")
    if m.imgsz < 32 or m.imgsz % 32 != 0:
        raise ConfigError(f"model.imgsz must be a multiple of 32 and >= 32, got {m.imgsz}")
    if c.width <= 0 or c.height <= 0:
        raise ConfigError("camera.width/height must be positive")
    if c.reconnect_attempts < 1:
        raise ConfigError("camera.reconnect_attempts must be >= 1")
    if not (10 <= c.vertical_fov_deg <= 170):
        raise ConfigError("camera.vertical_fov_deg must be between 10 and 170")

    if not a.class_map:
        raise ConfigError("alerts.class_map must define at least one category")
    for category, names in a.class_map.items():
        if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
            raise ConfigError(f"alerts.class_map[{category}] must be a non-empty list of class names")
    categories = set(a.class_map)
    class_names = {n for names in a.class_map.values() for n in names}
    for map_name, allowed in (
        ("priority_map", categories),
        ("cooldown_seconds", categories),
        ("object_heights_m", categories | class_names),  # per-category or per-model-class
    ):
        stray = sorted(set(getattr(a, map_name)) - allowed)
        if stray:
            raise ConfigError(f"alerts.{map_name} references categories not in class_map: {', '.join(stray)}")
    if a.default_cooldown < 0:
        raise ConfigError("alerts.default_cooldown must be >= 0")
    for name, val in a.cooldown_seconds.items():
        if not isinstance(val, (int, float)) or val < 0:
            raise ConfigError(f"alerts.cooldown_seconds[{name}] must be >= 0")
    for name, val in a.object_heights_m.items():
        if not isinstance(val, (int, float)) or val <= 0:
            raise ConfigError(f"alerts.object_heights_m[{name}] must be > 0")
    if not (0 < a.center_band < 1):
        raise ConfigError("alerts.center_band must be in (0, 1)")
    for map_name, upper in (("proximity_thresholds", 1.0), ("distance_thresholds_m", None)):
        th = getattr(a, map_name)
        if set(th) != {"near", "medium"}:
            raise ConfigError(f"alerts.{map_name} must define exactly 'near' and 'medium'")
        near, medium = th["near"], th["medium"]
        if not all(isinstance(v, (int, float)) and v > 0 for v in (near, medium)):
            raise ConfigError(f"alerts.{map_name} values must be positive numbers")
        if upper is not None and (near > upper or medium > upper):
            raise ConfigError(f"alerts.{map_name} values must be <= {upper}")
    if a.proximity_thresholds["near"] <= a.proximity_thresholds["medium"]:
        raise ConfigError("alerts.proximity_thresholds: 'near' (box area) must be larger than 'medium'")
    if a.distance_thresholds_m["near"] >= a.distance_thresholds_m["medium"]:
        raise ConfigError("alerts.distance_thresholds_m: 'near' (meters) must be smaller than 'medium'")
    if a.max_announcements < 1:
        raise ConfigError("alerts.max_announcements must be >= 1")
    if a.approach_ratio <= 1.0:
        raise ConfigError("alerts.approach_ratio must be > 1.0")
    if a.track_ttl_sec <= 0:
        raise ConfigError("alerts.track_ttl_sec must be > 0")

    if t.engine not in TTS_ENGINES:
        raise ConfigError(f"tts.engine must be one of {TTS_ENGINES}, got '{t.engine}'")
    if t.language not in SUPPORTED_LANGUAGES:
        raise ConfigError(f"tts.language must be one of {SUPPORTED_LANGUAGES}, got '{t.language}'")
    if not (0 <= t.volume <= 1):
        raise ConfigError("tts.volume must be in [0, 1]")
    if t.rate <= 0:
        raise ConfigError("tts.rate must be positive")

    if cfg.logging.level.upper() not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        raise ConfigError(f"logging.level is not a valid level: '{cfg.logging.level}'")
    if cfg.logging.max_session_logs < 1:
        raise ConfigError("logging.max_session_logs must be >= 1")

    if i.mode not in ("button", "continuous"):
        raise ConfigError(f"interaction.mode must be 'button' or 'continuous', got '{i.mode}'")


def resolve_path(path: str) -> str:
    """Resolves a config-relative path against the project root."""
    p = Path(path)
    return str(p if p.is_absolute() else PROJECT_ROOT / p)


def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> AppConfig:
    path = Path(path)
    if not path.is_absolute() and not path.exists():
        path = PROJECT_ROOT / path
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
    except FileNotFoundError as exc:
        raise ConfigError(f"Config file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"Config file is not valid YAML: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("Config file must contain a mapping of sections")
    sections = {f.name: f.type for f in dataclasses.fields(AppConfig)}
    unknown = sorted(set(raw) - set(sections))
    if unknown:
        raise ConfigError(f"Unknown config section(s): {', '.join(unknown)}")

    cfg = AppConfig(
        camera=_build(CameraConfig, "camera", raw.get("camera")),
        model=_build(ModelConfig, "model", raw.get("model")),
        alerts=_build(AlertConfig, "alerts", raw.get("alerts")),
        tts=_build(TTSConfig, "tts", raw.get("tts")),
        logging=_build(LoggingConfig, "logging", raw.get("logging")),
        interaction=_build(InteractionConfig, "interaction", raw.get("interaction")),
    )
    _validate(cfg)

    cfg.model.weights_path = resolve_path(cfg.model.weights_path)
    cfg.model.extra_weights = [resolve_path(p) for p in cfg.model.extra_weights]
    cfg.logging.log_dir = resolve_path(cfg.logging.log_dir)
    return cfg
