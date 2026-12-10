
import socket

import pytest

from deploylens.network import check_tcp_port


def test_check_open_port():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)

    host, port = server.getsockname()

    try:
        result = check_tcp_port(host, port)
        assert result is True
    finally:
        server.close()


def test_check_closed_port():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))

    host, port = server.getsockname()
    server.close()

    assert check_tcp_port(host, port) is False


def test_invalid_port():
    with pytest.raises(ValueError):
        check_tcp_port("127.0.0.1", 70000)
