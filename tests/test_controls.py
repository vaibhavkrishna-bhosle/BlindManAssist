from blind_assist import controls


def test_char_commands():
    assert controls.command_for_char(" ") == controls.SCAN
    assert controls.command_for_char("\r") == controls.SCAN
    assert controls.command_for_char("D") == controls.DESCRIBE
    assert controls.command_for_char("m") == controls.TOGGLE_MODE
    assert controls.command_for_char("q") == controls.QUIT
    assert controls.command_for_char("x") is None


def test_cv_key_codes():
    assert controls.command_for_cv_key(-1) is None
    assert controls.command_for_cv_key(ord(" ")) == controls.SCAN
    assert controls.command_for_cv_key(27) == controls.QUIT
    assert controls.command_for_cv_key(0x220000) == controls.SCAN  # PageDown (clicker)
    assert controls.command_for_cv_key(0x210000) == controls.DESCRIBE  # PageUp
    assert controls.command_for_cv_key(0x700000) is None  # F1: unmapped special key
