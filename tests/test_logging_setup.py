from __future__ import annotations

import logging
from pathlib import Path

import pytest

import src.logging_setup as logging_setup


def test_configure_logging_falls_back_when_log_directory_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A read-only filesystem must not prevent domain services from importing."""
    name = "tests.read_only_logging_fallback"
    logger = logging.getLogger(name)
    for handler in tuple(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    def unavailable(_log_dir: Path) -> None:
        raise PermissionError("synthetic read-only log directory")

    monkeypatch.setattr(logging_setup, "_build_handlers", unavailable)
    try:
        configured = logging_setup.configure_logging(name)
        assert configured is logger
        assert len(logger.handlers) == 1
        assert isinstance(logger.handlers[0], logging.StreamHandler)
        assert logger.propagate is False
    finally:
        for handler in tuple(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
