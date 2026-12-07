"""Bounded local transport for trusted voice components on Linux."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import stat
import struct


MAX_PACKET = 16384
PEER_CREDENTIALS = struct.Struct("3i")


def _trusted_path(path):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("the local voice socket requires an absolute path")
    directory = path.parent.lstat()
    if (
        not stat.S_ISDIR(directory.st_mode)
        or directory.st_uid != os.geteuid()
        or directory.st_mode & 0o077
    ):
        raise PermissionError("the local voice socket requires a private service directory")
    return path


def _verify_peer(connection):
    creds = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, PEER_CREDENTIALS.size)
    _, uid, _ = PEER_CREDENTIALS.unpack(creds)
    if uid != os.geteuid():
        raise PermissionError("unexpected local voice peer")


@contextmanager
def listen(path, *, timeout=2):
    path = _trusted_path(path)
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
        server.settimeout(timeout)
        # Refuse a preexisting endpoint. A live listener must never be replaced.
        server.bind(str(path))
        bound = path.lstat()
        try:
            path.chmod(0o600)
            server.listen(1)
            yield server
        finally:
            try:
                current = path.lstat()
            except FileNotFoundError:
                pass
            else:
                if os.path.samestat(bound, current):
                    path.unlink()


@contextmanager
def accept(server, *, timeout=2):
    connection, _ = server.accept()
    with connection:
        connection.settimeout(timeout)
        _verify_peer(connection)
        yield connection


@contextmanager
def connect(path, *, timeout=2):
    path = _trusted_path(path)
    endpoint = path.lstat()
    if not stat.S_ISSOCK(endpoint.st_mode) or endpoint.st_uid != os.geteuid():
        raise PermissionError("unexpected local voice endpoint")
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as connection:
        connection.settimeout(timeout)
        connection.connect(str(path))
        _verify_peer(connection)
        yield connection


def send(connection, message):
    if not isinstance(message, dict):
        raise ValueError("local voice packet must be an object")
    packet = json.dumps(message, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(packet) > MAX_PACKET:
        raise ValueError("local voice packet exceeds the size limit")
    if connection.send(packet) != len(packet):
        raise OSError("incomplete local voice packet")


def receive(connection):
    packet, _, flags, _ = connection.recvmsg(MAX_PACKET)
    if not packet or flags & socket.MSG_TRUNC:
        raise ValueError("invalid local voice packet size")
    try:
        message = json.loads(packet.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        raise ValueError("invalid local voice packet") from None
    if not isinstance(message, dict):
        raise ValueError("local voice packet must be an object")
    return message
