"""Open a local video without a debugging port or a signed-in profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def chrome():
    configured = os.environ.get("JUNS_FLOW_CHROME")
    if configured and Path(configured).is_file():
        return Path(configured)
    if sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            exe = root / "Google Chrome.app/Contents/MacOS/Google Chrome"
            if exe.is_file():
                return exe
        raise FileNotFoundError("Set JUNS_FLOW_CHROME to the Google Chrome executable")
    for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if key in os.environ:
            exe = Path(os.environ[key]) / "Google/Chrome/Application/chrome.exe"
            if exe.is_file():
                return exe
    raise FileNotFoundError("Set JUNS_FLOW_CHROME to chrome.exe")


def launch(movie):
    subprocess.Popen([sys.executable, "-I", __file__, str(chrome()), movie.as_uri()],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([sys.argv[1], "--user-data-dir=" + profile, "--no-first-run",
                        "--no-default-browser-check", sys.argv[2]], check=True)
