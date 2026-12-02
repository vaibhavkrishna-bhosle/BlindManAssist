import pytest

from blind_assist.config_manager import ConfigError, load_config


def _write(tmp_path, content):
    p = tmp_path / "config.yaml"
    p.write_text(content, encoding="utf-8")
    return str(p)


def test_load_full_config(tmp_path):
    path = _write(
        tmp_path,
        """
        camera:
          device_index: 1
          width: 320
          height: 240
        model:
          weights_path: models/yolov8n.pt
          confidence: 0.5
        alerts:
          class_map:
            person: [person]
          priority_map:
            person: 70
          cooldown_seconds:
            person: 2.0
        tts:
          rate: 200
        logging:
          log_dir: logs
        """,
    )
    cfg = load_config(path)
    assert cfg.camera.device_index == 1
    assert cfg.camera.width == 320
    assert cfg.model.confidence == 0.5
    assert cfg.alerts.class_map == {"person": ["person"]}
    assert cfg.tts.rate == 200


def test_missing_keys_fall_back_to_defaults(tmp_path):
    path = _write(
        tmp_path,
        """
        alerts:
          class_map:
            person: [person]
        """,
    )
    cfg = load_config(path)
    # camera section entirely absent -> defaults used
    assert cfg.camera.device_index == 0
    assert cfg.camera.width == 640
    assert cfg.model.confidence == 0.45


def test_invalid_confidence_raises(tmp_path):
    path = _write(
        tmp_path,
        """
        model:
          confidence: 1.5
        alerts:
          class_map:
            person: [person]
        """,
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_empty_class_map_raises(tmp_path):
    path = _write(tmp_path, "alerts:\n  class_map: {}\n")
    with pytest.raises(ConfigError):
        load_config(path)


def test_negative_cooldown_raises(tmp_path):
    path = _write(
        tmp_path,
        """
        alerts:
          class_map:
            person: [person]
          cooldown_seconds:
            person: -1
        """,
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_interaction_config_loading(tmp_path):
    path = _write(
        tmp_path,
        """
        alerts:
          class_map:
            person: [person]
        interaction:
          mode: continuous
          feedback_on_empty: false
        """,
    )
    cfg = load_config(path)
    assert cfg.interaction.mode == "continuous"
    assert cfg.interaction.feedback_on_empty is False


def test_invalid_interaction_mode_raises(tmp_path):
    path = _write(
        tmp_path,
        """
        alerts:
          class_map:
            person: [person]
        interaction:
          mode: invalid_mode
        """,
    )
    with pytest.raises(ConfigError):
        load_config(path)

