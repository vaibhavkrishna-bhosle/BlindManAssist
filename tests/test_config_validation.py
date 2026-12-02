import pytest

from blind_assist.config_manager import DEFAULT_CONFIG_PATH, PROJECT_ROOT, ConfigError, load_config

BASE = "alerts:\n  class_map:\n    person: [person]\n"


def _write(tmp_path, content):
    p = tmp_path / "config.yaml"
    p.write_text(content, encoding="utf-8")
    return str(p)


def test_shipped_config_loads():
    cfg = load_config(DEFAULT_CONFIG_PATH)
    assert cfg.model.weights_path.startswith(str(PROJECT_ROOT))


@pytest.mark.parametrize(
    "extra, message",
    [
        ("camera:\n  widht: 640\n", "Unknown key"),
        ("bogus_section: {}\n", "Unknown config section"),
        ("camera:\n  width: wide\n", "must be an integer"),
        ("interaction:\n  feedback_on_empty: 'no'\n", "true/false"),
        ("tts:\n  engine: espeak\n", "tts.engine"),
        ("tts:\n  language: fr\n", "tts.language"),
        ("logging:\n  level: LOUD\n", "logging.level"),
        ("alerts:\n  class_map:\n    person: [person]\n  priority_map:\n    ghost: 5\n", "not in class_map"),
        (
            "alerts:\n  class_map:\n    person: [person]\n  proximity_thresholds:\n    near: 0.05\n    medium: 0.1\n",
            "near",
        ),
        (
            "alerts:\n  class_map:\n    person: [person]\n  distance_thresholds_m:\n    near: 5\n    medium: 2\n",
            "near",
        ),
        ("model:\n  imgsz: 300\n", "imgsz"),
    ],
)
def test_invalid_configs_raise_config_error(tmp_path, extra, message):
    content = extra if extra.startswith("alerts") else BASE + extra
    with pytest.raises(ConfigError, match=message):
        load_config(_write(tmp_path, content))


def test_broken_yaml_is_config_error(tmp_path):
    with pytest.raises(ConfigError, match="not valid YAML"):
        load_config(_write(tmp_path, "alerts: [unclosed\n"))


def test_missing_file_is_config_error(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")


def test_relative_paths_resolve_to_project_root(tmp_path):
    cfg = load_config(_write(tmp_path, BASE + "model:\n  extra_weights: [models/x.pt]\n"))
    assert cfg.model.extra_weights == [str(PROJECT_ROOT / "models" / "x.pt")]
    assert cfg.logging.log_dir == str(PROJECT_ROOT / "logs")
