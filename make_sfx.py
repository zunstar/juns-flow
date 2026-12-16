"""효과음 다섯 개를 numpy 로 직접 합성해 assets/sfx/*.wav 로 쓴다. 남의 소리 파일은 쓰지 않는다(권리 문제).
같은 코드는 늘 같은 파일을 만든다(난수 씨앗 고정). 사용: make_sfx.py"""
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 48000
PEAK = 0.45  # 나레이터 줄의 최고 크기(0.37~0.50, 2026-10-30 ep02 에서 잼)와 같게 맞춘다. 영상에 섞을 때 assemble.swift 가 여기서 -12 dB 낮춘다
OUT_DIR = Path(__file__).resolve().parent / "work" / "sfx"


def seconds_axis(length):
    return np.arange(int(length * SAMPLE_RATE)) / SAMPLE_RATE


def whoosh():
    """0.35초. 잡음에 띠 필터를 걸고 중심 주파수를 300 Hz 에서 4 kHz 로 쓸어 올린다."""
    t = seconds_axis(0.35)
    noise = np.random.default_rng(7).standard_normal(len(t))
    center = 300 * (4000 / 300) ** (t / t[-1])
    q = 1 / 1.5
    low = band = 0.0
    out = np.empty(len(t))
    for i, sample in enumerate(noise):  # 상태 변수 필터
        f = 2 * np.sin(np.pi * center[i] / SAMPLE_RATE)
        low += f * band
        band += f * (sample - low - q * band)
        out[i] = band
    x = t / t[-1]
    return out * np.sin(np.pi * x ** 0.7) ** 2


def pop():
    """0.12초. 높은 음에서 빠르게 내려오는 짧은 톤."""
    t = seconds_axis(0.12)
    phase = 2 * np.pi * np.cumsum(500 + 700 * np.exp(-t / 0.02)) / SAMPLE_RATE
    return np.sin(phase) * np.minimum(1, t / 0.004) * np.exp(-t / 0.025)


def thump():
    """0.3초. 120 Hz 에서 45 Hz 로 떨어지는 낮은 타격에 짧은 둔탁한 잡음을 얹는다."""
    t = seconds_axis(0.3)
    phase = 2 * np.pi * np.cumsum(45 + 75 * np.exp(-t / 0.05)) / SAMPLE_RATE
    click = np.random.default_rng(11).standard_normal(len(t)) * np.exp(-t / 0.008)
    click = np.convolve(click, np.ones(24) / 24, mode="same")  # 낮은 대역만 남긴다
    return np.sin(phase) * np.exp(-t / 0.09) + 0.5 * click


def ding():
    """0.7초. 1320 Hz 에 배음 둘을 얹은 맑은 종소리."""
    t = seconds_axis(0.7)
    tone = np.sin(2 * np.pi * 1320 * t) + 0.3 * np.sin(2 * np.pi * 2640 * t) + 0.1 * np.sin(2 * np.pi * 3960 * t)
    return tone * np.minimum(1, t / 0.003) * np.exp(-t / 0.25)


def glass():
    """0.8초. 유리가 깨지는 소리: 처음의 높은 잡음 한 번(고역만 남긴다)에, 높은 음의 짧은 조각 소리 서른 개를 흩뿌린다."""
    t = seconds_axis(0.8)
    rng = np.random.default_rng(13)
    crack = np.diff(rng.standard_normal(len(t) + 1)) * np.exp(-t / 0.035)   # 차분으로 낮은 대역을 덜어 쨍하게
    shards = np.zeros(len(t))
    for _ in range(30):
        onset = rng.uniform(0.0, 0.55) ** 1.6 / 0.55 ** 0.6        # 앞쪽에 몰린다
        frequency = rng.uniform(2500, 8500)
        decay = rng.uniform(0.02, 0.09)
        local = np.clip(t - onset, 0, None)
        shards += (t >= onset) * np.sin(2 * np.pi * frequency * local) * np.exp(-local / decay) * np.exp(-onset / 0.3) * rng.uniform(0.3, 1.0)
    return 1.0 * crack + 0.6 * shards


def finish(signal):
    """앞뒤 5 ms 를 0 으로 잇고 PEAK 에 맞춘다. 16비트 정수로."""
    ramp = int(0.005 * SAMPLE_RATE)
    signal[:ramp] *= np.linspace(0, 1, ramp)
    signal[-ramp:] *= np.linspace(1, 0, ramp)
    signal = signal / np.abs(signal).max() * PEAK
    return np.round(signal * 32767).astype(np.int16)


def generate(out_dir=OUT_DIR):
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, make in {"whoosh": whoosh, "pop": pop, "thump": thump, "ding": ding, "glass": glass}.items():
        with wave.open(str(out_dir / f"{name}.wav"), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(SAMPLE_RATE)
            out.writeframes(finish(make()).tobytes())


if __name__ == "__main__":
    generate()
    print(f"[sfx] {OUT_DIR}")
