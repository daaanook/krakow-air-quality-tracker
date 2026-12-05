"""Tests for src/logging_setup.py. Run from the project folder:  python3 -m pytest"""
import logging
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import logging_setup  # noqa: E402


def test_setup_logging_uses_the_common_format_and_level():
    with mock.patch.object(logging, "basicConfig") as basic_config:
        logging_setup.setup_logging()
    basic_config.assert_called_once_with(level=logging.INFO, format=logging_setup.FORMAT)


def test_format_has_time_level_and_message():
    for part in ("%(asctime)s", "%(levelname)s", "%(message)s"):
        assert part in logging_setup.FORMAT
