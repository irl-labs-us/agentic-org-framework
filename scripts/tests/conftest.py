"""Prevent caller checkout state from redirecting temporary Git fixture writes."""
import os
import pytest


@pytest.fixture(autouse=True)
def isolated_git_environment(monkeypatch):
    # Individual cases may inject controlled Git settings after this boundary.
    for name in tuple(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
