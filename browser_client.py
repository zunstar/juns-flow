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
    connected = False
    try:
        address, key = json.loads(SESSION.read_text(encoding="ascii"))
        if not address.startswith(PREFIX) or not re.fullmatch("[0-9a-f]{32}", address[len(PREFIX):]):
            raise ValueError
        with Client(address, family="AF_PIPE", authkey=bytes.fromhex(key)) as client:
            connected = True
            client.send_bytes(payload)
            if client.poll(20):
                return json.loads(client.recv_bytes(2097152))
    except (OSError, EOFError, AuthenticationError, ValueError):
        pass
    if connected:
        return {"error": "Outcome unknown. Inspect before any further action. Never repeat a submission."}
    return {"error": HELP}


async def request_async(scope, op, **params):
    """Keep the MCP event loop free while waiting for the local host."""
    import asyncio
    return await asyncio.to_thread(request, scope, op, **params)


async def request_site(routes, op, tab=None, **params):
    """Route one product action using a fresh list of approved (origin, scope) pairs."""
    if tab is not None and (type(tab) is not int or tab <= 0):
        return {"error": "Choose a positive integer tab ID."}
    directory = await request_async("browser", "tabs")
    invalid = {"error": "Invalid approved tab list. Check JUNS Browser."}
    if not isinstance(directory, dict):
        return invalid
    if "error" in directory:
        return {"error": directory["error"]}
    if not isinstance(directory.get("tabs"), list):
        return invalid

    seen = set()
    matches = {}
    for row in directory["tabs"]:
        if not isinstance(row, dict):
            return invalid
        number, site, scope = row.get("tab"), row.get("site"), row.get("scope")
        if (type(number) is not int or number <= 0 or number in seen
                or not isinstance(site, str) or not isinstance(scope, str)):
            return invalid
        seen.add(number)
        if (site, scope) in routes:
            matches[number] = (site, routes[site, scope])

    tabs = [{"tab": number, "site": site} for number, (site, _) in matches.items()]
    if op == "tabs":
        return {"tabs": tabs}
    if tab is None and len(matches) == 1:
        tab = next(iter(matches))
    if tab not in matches:
        return {"error": "Choose an approved tab ID." if matches else
                "Approve the target tab with the JUNS Browser icon.", "tabs": tabs}
    site, scope = matches[tab]
    if scope == "browser" and directory.get("siteGuard") is not True:
        return {"error": "Update the JUNS Browser Chrome extension to 0.3.0 or later for this site."}
    reply = await request_async(scope, op, tab=tab, expectedSite=site, **params)
    if not isinstance(reply, dict):
        return {"error": "Outcome unknown. Inspect again. Never repeat a submission."}
    if op == "inspect" and "error" not in reply:
        return {**reply, "tab": tab}
    return reply
