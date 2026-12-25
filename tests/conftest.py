"""Shared test setup: the tests must never use the real network.

Every test that needs data builds a small database or fake response itself.
If some code tries to open a network connection, the test fails with a clear message
instead of silently calling the Open-Meteo API (slow, flaky, and the data would change).
"""
import socket

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise RuntimeError("Network access is not allowed in tests: use a fake response instead")

    monkeypatch.setattr(socket.socket, "connect", refuse)
