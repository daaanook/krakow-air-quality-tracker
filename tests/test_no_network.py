import socket

import pytest


def test_real_connections_are_blocked_in_tests():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        with pytest.raises(RuntimeError, match="Network access is not allowed"):
            sock.connect(("example.com", 80))
    finally:
        sock.close()
