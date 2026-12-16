"""Run explicitly from the user's setup command only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from juns_platform import require_platform

ROOT = Path(__file__).resolve().parent
NAME = "juns-flow"
COMMAND = [sys.executable, "-X", "utf8", str(ROOT / "juns_flow.py"), "mcp"]


def cli(exe, *args):
    return subprocess.run([exe, "mcp", *args], capture_output=True, encoding="utf-8",
                          errors="replace", timeout=60, stdin=subprocess.DEVNULL)


def ensure_server(app, exe):
    def lookup():
        result = cli(exe, "get", NAME, *(["--json"] if app == "codex" else []))
        if result.returncode:
            message = (result.stdout + result.stderr).lower()
            if ("no mcp server named" in message and NAME in message) or "no mcp server found" in message:
                return False
            raise RuntimeError(f"{app} mcp get {NAME} failed. Check CLI configuration.")
        if app == "codex":
            transport = json.loads(result.stdout).get("transport", {})
            matches = [transport.get("command"), *transport.get("args", [])] == COMMAND
        else:
            matches = all(value in result.stdout for value in (COMMAND[0], COMMAND[3], "mcp"))
        if not matches:
            raise RuntimeError(f"{app} already has a different {NAME} registration. Kept unchanged.")
        return True

    if not lookup():
        scope = ["--scope", "user"] if app == "claude" else []
        if cli(exe, "add", *scope, NAME, "--", *COMMAND).returncode or not lookup():
            raise RuntimeError(f"{app} registration failed. Check {app} mcp get {NAME}.")
    print(f"{app} MCP OK")


def skills(app):
    home = Path.home()
    target = (Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude")
              if app == "claude" else home / ".agents") / "skills"
    for src in sorted((ROOT / "skills").glob("juns-flow-*/SKILL.md")):
        folder = target / src.parent.name
        dst = folder / src.name
        if folder.is_symlink() or dst.is_symlink():
            raise RuntimeError(f"Kept existing link: {folder}")
        folder.mkdir(exist_ok=True, parents=True)
        if dst.exists():
            if dst.read_bytes() != src.read_bytes():
                raise RuntimeError(f"Kept modified skill: {dst}")
        else:
            with dst.open("xb") as out:
                out.write(src.read_bytes())
    print(f"{app} skills OK")


def main():
    require_platform()
    failed = False
    detected = False
    for app in ("codex", "claude"):
        exe = shutil.which(app)
        if not exe:
            continue
        detected = True
        try:
            ensure_server(app, exe)
            skills(app)
        except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
            print(str(exc), file=sys.stderr)
            failed = True
    if not detected:
        print("No Codex or Claude Code CLI found. Install a CLI and rerun setup.", file=sys.stderr)
        return 1
    if failed:
        print("Setup incomplete. Resolve the reported issue and rerun setup.", file=sys.stderr)
        return 1
    print("Restart the AI client. Chrome access requires JUNS Browser.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
