# -*- coding: utf-8 -*-
"""生成全程音效底轨：把 ding/dong 按字幕时间叠加成一条 wav（给 ffmpeg 合片用）。

用法：
    python make_sfx_track.py --lines lines.json --ding ding.wav --dong dong.wav \
        --duration 201.867 -o sfx.wav
"""
import argparse
import json
import wave

import numpy as np

STRONG = {"货物进出口", "技术进出口", "进出口代理", "进出口权", "出口退税", "进出口备案"}


def load(p):
    w = wave.open(p)
    n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
    d = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        d = np.stack([d, d], axis=1)
    else:
        d = d.reshape(-1, 2)
    return d, sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", required=True)
    ap.add_argument("--ding", required=True)
    ap.add_argument("--dong", required=True)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--gain", type=float, default=0.18)
    ap.add_argument("-o", "--out", default="sfx.wav")
    args = ap.parse_args()

    lines = json.load(open(args.lines, encoding="utf-8"))
    ding, sr = load(args.ding)
    dong, _ = load(args.dong)
    N = int(args.duration * sr) + 1
    buf = np.zeros((N, 2), dtype=np.float32)
    n = 0
    for ln in lines:
        if not ln.get("sfx"):
            continue
        snd = dong if any(k in ln["text"] for k in STRONG) else ding
        off = int(round(ln["start"] * sr))
        end = min(N, off + len(snd))
        buf[off:end] += snd[:end - off] * args.gain
        n += 1
    w = wave.open(args.out, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()
    print("sfx", n, "->", args.out, "dur", round(N / sr, 2))


if __name__ == "__main__":
    main()
