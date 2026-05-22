"""Framing NDJSON sobre TCP: uma mensagem JSON por linha."""

from __future__ import annotations

import json
import socket
from typing import Any


class ConnectionClosed(Exception):
    pass


def send_msg(sock: socket.socket, msg: dict[str, Any]) -> None:
    data = (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")
    sock.sendall(data)


def recv_msg(rfile) -> dict[str, Any]:
    line = rfile.readline()
    if not line:
        raise ConnectionClosed("peer closed connection")
    return json.loads(line.decode("utf-8"))


def make_rfile(sock: socket.socket):
    return sock.makefile("rb")
