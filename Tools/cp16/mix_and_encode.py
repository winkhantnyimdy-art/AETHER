#!/usr/bin/env python3
"""CP16 offline showcase encoder.

Turns the frame sequence + audio event log written by M03ShowcaseRunner into the
90-second vertical TikTok MP4:

  frames/00000.jpg ...  frames/NNNNN.jpg   (1080x1920, 30 fps, JPEG)
  audio-events.json   {"fps", "width", "height", "master", "sounds":[{t, clip, volume, pitch}]}
  ambient.json        [gain per captured frame]

Every game AudioSource is 2D, so the mix rebuilt here is sample-exact with what the
player heard, minus the listener master gain which is applied at the end.
"""

import json
import os
import subprocess
import sys
import wave

import numpy as np

SR = 48000
CLIPS = os.path.join("Assets", "AETHER", "M03", "Audio", "Clips")


def read_wav(path):
    with wave.open(path, "rb") as w:
        channels = w.getnchannels()
        width = w.getsampwidth()
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    dtype = {1: np.uint8, 2: np.int16, 4: np.int32}[width]
    data = np.frombuffer(raw, dtype=dtype).astype(np.float64)
    if width == 1:
        data = (data - 128.0) / 128.0
    elif width == 2:
        data /= 32768.0
    else:
        data /= 2147483648.0
    data = data.reshape(-1, channels).mean(axis=1)
    return data, rate


def resample(data, src_rate, dst_rate):
    if src_rate == dst_rate or data.size == 0:
        return data
    n = int(round(data.size * dst_rate / src_rate))
    src = np.arange(data.size)
    return np.interp(np.linspace(0, data.size - 1, n), src, data)


def pitched(data, rate, pitch):
    """AudioSource.pitch: playback speed multiplier, output length / pitch."""
    if abs(pitch - 1.0) < 1e-4 or data.size == 0:
        return data
    out_len = max(1, int(round(data.size / pitch)))
    pos = np.arange(out_len) * pitch
    return np.interp(pos, np.arange(data.size), data)


def main(showcase_dir, out_mp4):
    with open(os.path.join(showcase_dir, "audio-events.json"), encoding="utf-8") as f:
        events = json.load(f)
    with open(os.path.join(showcase_dir, "ambient.json"), encoding="utf-8") as f:
        ambient = json.load(f)

    frames = sorted(f for f in os.listdir(os.path.join(showcase_dir, "frames")) if f.endswith(".jpg"))
    if not frames:
        raise SystemExit("no frames in " + showcase_dir)
    fps = events.get("fps", 30)
    duration = len(frames) / float(fps)
    n = int(round(duration * SR))
    print(f"frames={len(frames)} duration={duration:.3f}s samples={n}")

    master = float(events.get("master", 1.0))

    # Ambience: loop the breeze under the frame-accurate gain envelope.
    amb, amb_rate = read_wav(os.path.join(CLIPS, "amb_forest_breeze.wav"))
    amb = resample(amb, amb_rate, SR)
    reps = int(np.ceil(n / amb.size)) + 1
    amb = np.tile(amb, reps)[:n]
    if ambient:
        env = np.array(ambient, dtype=np.float64)
        idx = np.minimum((np.arange(n) / SR * fps).astype(int), env.size - 1)
        gains = env[idx]
        # 60 ms smoothing removes the per-frame zipper without losing the gusts.
        k = max(1, int(0.06 * SR))
        gains = np.convolve(gains, np.ones(k) / k, mode="same")
        amb *= gains
    mix = amb.copy()

    cache = {}
    played = 0
    for e in events.get("sounds", []):
        name = e["clip"]
        if name not in cache:
            data, rate = read_wav(os.path.join(CLIPS, name + ".wav"))
            cache[name] = resample(data, rate, SR)
        clip = pitched(cache[name], SR, float(e.get("pitch", 1.0)))
        start = int(round(float(e["t"]) * SR))
        if start >= n:
            continue
        end = min(n, start + clip.size)
        if end <= start:
            continue
        mix[start:end] += clip[: end - start] * float(e["volume"])
        played += 1
    print(f"events={played} clips={sorted(cache)}")

    mix *= master
    peak = float(np.max(np.abs(mix))) if n else 0.0
    if peak > 0.80:  # gentle knee, then normalize the remainder
        mix = np.sign(mix) * (0.80 + 0.12 * np.tanh((np.abs(mix) - 0.80) / 0.12))
    mix *= 0.89 / max(1e-9, float(np.max(np.abs(mix))))

    fade_in = int(0.35 * SR)
    fade_out = int(0.60 * SR)
    mix[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    mix[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    stereo = np.repeat(mix[:, None], 2, axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    wav_path = os.path.join(showcase_dir, "showcase_mix.wav")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"mix written: {wav_path} peak_in={peak:.3f}")

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-framerate", str(fps), "-i", os.path.join(showcase_dir, "frames", "%05d.jpg"),
        "-i", wav_path,
        # JPEG sources are full-range; convert to limited-range 4:2:0 or the output is
        # tagged yuvj420p (full range), which TikTok/ffprobe reject as yuv420p.
        "-vf", "scale=1080:1920:in_range=full:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-profile:v", "high", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-shortest", out_mp4,
    ]
    print("running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("encoded:", out_mp4)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
