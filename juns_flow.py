"""JUNS Flow — local MCP and CLI. All media lives under work/."""
import argparse
import os
import hands  # Checks the OS before loading production dependencies.
import json
import re
import shutil
import subprocess
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from uuid import uuid4
import sys

from mcp.server.fastmcp import FastMCP
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

import chrome_preview
import loudnorm
import make_sfx

BASE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("JUNS_FLOW_PROJECTS", BASE / "work"))
if not shutil.which("ffmpeg"):
    from imageio_ffmpeg import get_ffmpeg_exe
    binary = Path(get_ffmpeg_exe())
    tools = BASE / ".venv" / "juns-flow-tools"
    tools.mkdir(parents=True, exist_ok=True)
    dest = tools / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not dest.exists():
        try:
            dest.hardlink_to(binary)
        except FileExistsError:
            pass
        except OSError:
            shutil.copy2(binary, dest)
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ.get("PATH", "")
mcp = FastMCP("JUNS Flow")
hands.attach(mcp)


@mcp.tool()
def production_guide(stage: str = "producer") -> str:
    """Read the bundled producer, flow or review skill before working on that stage."""
    if stage not in ("producer", "flow", "review"):
        raise ValueError("Choose producer, flow or review")
    return (BASE / "skills" / ("juns-flow-" + stage) / "SKILL.md").read_text(encoding="utf-8")


class Scene(BaseModel):
    clip: str = Field(pattern=r"^[a-zA-Z0-9_-]+\.mp4$")
    seconds: float = Field(gt=0, le=60)
    caption: str = Field(max_length=100)
    prompt: str = Field(default="", max_length=3000)


def folder(name):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
        raise ValueError("Use a short project name with letters, digits, - or _")
    path = ROOT / name
    if ROOT.is_symlink() or path.is_symlink():
        raise ValueError("Symlink not allowed")
    return path


def run(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", *args],
                   check=True, stdout=subprocess.DEVNULL, timeout=600)


@mcp.tool()
def doctor() -> dict:
    """Show local dependencies and the media workspace. No network requests."""
    return {"browser": "@zunstar/browser", "work": str(ROOT), "ffmpeg": shutil.which("ffmpeg"),
            "transport": "Named Pipe" if sys.platform == "win32" else "Unix socket",
            "preview": preview_available()}


@mcp.tool()
def create_project(name: str, scenes: list[Scene]) -> str:
    """Create a new storyboard. Copy numbered MP4 clips and optional voice.wav here."""
    if not 1 <= len(scenes) <= 40:
        raise ValueError("Expected 1–40 scenes")
    path = folder(name)
    path.mkdir(parents=True, exist_ok=False)
    (path / "story.json").write_text(json.dumps(
        [s.model_dump() for s in scenes], ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def read_story(path):
    story = path / "story.json"
    if story.is_symlink():
        raise ValueError("Invalid storyboard")
    scenes = [Scene.model_validate(s) for s in json.loads(story.read_text(encoding="utf-8-sig"))]
    if not 1 <= len(scenes) <= 40:
        raise ValueError("Expected 1–40 scenes")
    return scenes


@mcp.tool()
def import_clip(name: str, download: str, clip: str) -> str:
    """Copy one explicitly selected MP4 from Downloads into a missing storyboard slot."""
    path = folder(name)
    if clip not in {scene.clip for scene in read_story(path)}:
        raise ValueError("Choose a storyboard clip")
    if Path(download).name != download or not download.lower().endswith(".mp4"):
        raise ValueError("Expected a single MP4 filename")
    source = Path.home() / "Downloads" / download
    if source.is_symlink() or not source.is_file():
        raise ValueError("Expected a completed local MP4")
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        saved = Path(tmp) / "clip.mp4"
        shutil.copyfile(source, saved)
        run("-protocol_whitelist", "file", "-f", "mov", "-i", saved,
            "-map", "0:v:0", "-frames:v", "1", "-f", "null", "-")
        (path / clip).hardlink_to(saved)
    return str(path / clip)


@mcp.tool()
def status(name: str) -> dict:
    """Check missing clips before resuming. Never submit paid jobs automatically."""
    path = folder(name)
    return {"missing": [s.clip for s in read_story(path) if not (path/s.clip).is_file()],
            "outputs": sorted(p.name for p in path.glob("render-*.mp4"))}


def title(text, target):
    canvas = Image.new("RGBA", (720, 1280))
    draw = ImageDraw.Draw(canvas)
    font_path = next((f for f in [str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/malgun.ttf"),
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"] if Path(f).exists()), None)
    if not font_path and not text.isascii():
        raise ValueError("Install Noto Sans CJK")
    font = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default(size=42)
    if any(draw.textlength(line, font=font) > 650 for line in text.splitlines()) or len(text.splitlines()) > 3:
        raise ValueError("Split caption into up to three shorter lines")
    draw.multiline_text((360, 940), text, font=font, anchor="mm", align="center",
                        fill="white", stroke_width=4, stroke_fill="black")
    canvas.save(target)


@mcp.tool()
def render_video(name: str) -> str:
    """Render vertical MP4. Clips are cropped and looped. Optional voice.wav replaces clip audio."""
    path = folder(name)
    scenes = read_story(path)
    voice = path / "voice.wav"
    if voice.is_symlink() or any((path/s.clip).is_symlink() for s in scenes):
        raise ValueError("Use local files")
    result = path / f"render-{uuid4().hex[:10]}.mp4"
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        tmp = Path(tmp)
        for i, scene in enumerate(scenes):
            png = tmp / f"{i}.png"
            title(scene.caption, png)
            run("-protocol_whitelist", "file", "-f", "mov", "-stream_loop", "-1",
                "-i", path/scene.clip, "-i", png, "-filter_complex",
                "[0:v]fps=30,scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1[v];[v][1:v]overlay=0:0[out]",
                "-map", "[out]", "-t", str(scene.seconds), "-c:v", "libx264",
                "-pix_fmt", "yuv420p", tmp/f"{i}.mp4")
        listing = tmp / "clips.txt"
        listing.write_text("".join(f"file '{i}.mp4'\n" for i in range(len(scenes))))
        audio = ["-f","wav","-i",voice,"-af","apad","-shortest","-c:a","aac"] if voice.exists() else []
        output = tmp / "video.mp4"
        run("-f","concat","-safe","1","-i",listing,*audio,"-c:v","copy",output)
        if voice.exists():
            with redirect_stdout(sys.stderr):
                loudnorm.normalize(output, -14, -1)
        output.rename(result)
    return str(result)


def preview_available():
    try:
        return chrome_preview.chrome().is_file()
    except FileNotFoundError:
        return False


def pipe_binary():
    return BASE / "chrome-pipe/target/release/juns-flow-pipe"


@mcp.tool()
def preview(name: str, filename: str) -> str:
    """Open a temporary Chrome window only when the user explicitly requests a preview window. Close it manually unless using the optional macOS Rust build."""
    if not re.fullmatch(r"render-[a-f0-9]{10}\.mp4", filename):
        raise ValueError("Choose an output from status")
    movie = folder(name)/filename
    if movie.is_symlink() or not movie.is_file():
        raise ValueError("Missing local render")
    if sys.platform == "win32" or not pipe_binary().is_file():
        chrome_preview.launch(movie)
        return "Preview requested. Close the temporary Chrome window when done."
    subprocess.Popen([pipe_binary(), movie.as_uri()], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return "Preview process started. Check the Chrome window."


def demo():
    name = "demo-" + uuid4().hex[:6]
    path = Path(create_project(name, [Scene(clip="01.mp4", seconds=4, caption="JUNS Flow!")]))
    run("-f","lavfi","-i","testsrc2=size=720x1280:rate=30","-t","4","-c:v","libx264",path/"01.mp4")
    make_sfx.generate(path)
    run("-stream_loop","-1","-i",path/"ding.wav","-t","4",path/"voice.wav")
    return render_video(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["doctor","demo","render","mcp"])
    parser.add_argument("project", nargs="?")
    args = parser.parse_args()
    if args.action == "mcp":
        mcp.run(transport="stdio")
    elif args.action == "render":
        print(render_video(args.project or ""))
    else:
        print(doctor() if args.action == "doctor" else demo())
