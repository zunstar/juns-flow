"""mp4 의 소리를 통합 라우드니스 -16 LUFS 로 맞춘다. 영상 스트림은 복사하고 소리만 다시 인코딩한다.
loudnorm 필터 한 번 거치기(linear)는 말소리처럼 피크가 높은 소리에서 피크 한도(-1.5 dBTP)에 막혀 -15 LUFS 근처에서 멈췄다.
그래서 loudnorm 으로 잰 값을 기준으로 이득(gain)을 주고 리미터로 피크를 눌러, 맞출 때까지 원본에서 다시 인코딩한다.
사용: loudnorm.py <mp4> [--lufs -14] [--tp -1]   (제자리에서 바꾸고, 맞춘 뒤 측정값을 출력한다. 인자가 없으면 -16 LUFS, 리미터 0.7)"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

TARGET_LUFS = -16.0  # -14 에 맞추려 컴프레서로 누른 판보다 처리하지 않은 판이 낫다는 대표의 귀를 따라 낮췄다(2026-10-30)
TOLERANCE_LUFS = 0.3
LIMIT_LINEAR = 0.7  # 약 -3 dBFS. AAC 로 줄이면 피크가 1~2 dB 솟아서(-1.5 로 두었을 때 +0.3 dBFS 까지 갔다) 여유를 둔다
MAX_ATTEMPTS = 6
AAC_OVERSHOOT_DB = 2.0  # --tp 를 줄 때 리미터를 목표 피크보다 이만큼 낮게 건다(위 LIMIT_LINEAR 의 까닭과 같다)


def measure(path):
    """loudnorm 필터가 재는 통합 라우드니스(LUFS)."""
    result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                             f"loudnorm=I={TARGET_LUFS}:print_format=json", "-f", "null", "-"],
                            capture_output=True, encoding="utf-8", errors="replace", check=True)
    return float(json.loads(result.stderr[result.stderr.rindex("{"):result.stderr.rindex("}") + 1])["input_i"])


def limiter_limit(true_peak=None):
    """리미터 한도(선형). true_peak(dBTP)를 주지 않으면 지금까지 쓰던 값 그대로다."""
    return LIMIT_LINEAR if true_peak is None else 10 ** ((true_peak - AAC_OVERSHOOT_DB) / 20)


def encode(source, target, gain_db, limit=LIMIT_LINEAR):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(source), "-map", "0:v", "-map", "0:a", "-c:v", "copy",
                    "-af", f"volume={gain_db:.3f}dB,alimiter=limit={limit}:attack=5:release=50:level=0",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", str(target)], check=True)


def normalize(path, target=TARGET_LUFS, true_peak=None):
    """제자리에서 라우드니스를 맞추고, 맞춘 뒤 다시 잰 통합 라우드니스(LUFS)를 돌려준다."""
    path = Path(path)
    original = measure(path)
    gain_db = target - original
    limit = limiter_limit(true_peak)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        normalized = Path(tmp, path.name)
        for attempt in range(1, MAX_ATTEMPTS + 1):
            encode(path, normalized, gain_db, limit)
            measured = measure(normalized)
            if abs(measured - target) <= TOLERANCE_LUFS:
                break
            gain_db += target - measured
        else:
            raise RuntimeError(f"{MAX_ATTEMPTS}번 시도해도 못 맞춤: {measured:.1f} LUFS")
        normalized.replace(path)
    print(f"[loudnorm] {path.name}: {original:.1f} -> {measured:.1f} LUFS (목표 {target:.0f}, 이득 {gain_db:+.1f} dB, {attempt}번째에 맞춤)")
    return measured


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="mp4 의 소리를 통합 라우드니스 목표에 맞춘다(제자리에서)")
    parser.add_argument("mp4")
    parser.add_argument("--lufs", type=float, default=TARGET_LUFS, help=f"목표 통합 라우드니스(기본 {TARGET_LUFS:.0f})")
    parser.add_argument("--tp", type=float, default=None, help="목표 최대 피크 dBTP. 주면 리미터 한도를 이 값에서 정한다")
    arguments = parser.parse_args()
    normalize(arguments.mp4, arguments.lufs, arguments.tp)
