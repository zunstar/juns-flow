"""JUNS Browser protocol 1. Generated clients come from packages/protocol/client.py."""
import json
import os
from pathlib import Path
import socket
import sys

SOCKET = str(Path.home() / ".juns-browser" / "hands.sock")
HELP = "Start JUNS Browser, then click its icon in the target tab. Inspect before retrying."


def request(scope, op, **params):
    payload = json.dumps(dict(protocol=1, scope=scope, op=op, **params), ensure_ascii=False).encode()
    if len(payload) >= 16384:
        raise ValueError("Request too large")
    if sys.platform == "win32":
        return _windows(payload)
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(20)
        try:
            client.connect(SOCKET)
        except OSError:
            return {"error": HELP}
        try:
            client.sendall(payload + b"\n")
            return json.loads(client.makefile("rb").readline(2097152))
        except (OSError, ValueError):
            return {"error": "Outcome unknown. Inspect before any further action."}


def _windows(payload):
    from multiprocessing.connection import Client
    SESSION = Path(os.environ["LOCALAPPDATA"]) / "JUNSBrowser/session.json"
    PREFIX = r"\\.\pipe\juns-browser-"
    import re
    from multiprocessing import AuthenticationError
    try:
        address, key = json.loads(SESSION.read_text(encoding="ascii"))
        if not address.startswith(PREFIX) or not re.fullmatch("[0-9a-f]{32}", address[len(PREFIX):]):
            raise ValueError
        with Client(address, family="AF_PIPE", authkey=bytes.fromhex(key)) as client:
            client.send_bytes(payload)
            if client.poll(20):
                return json.loads(client.recv_bytes(2097152))
    except (OSError, EOFError, AuthenticationError, ValueError):
        pass
    return {"error": "Start JUNS Browser. Check tab approval before retrying any action."}
