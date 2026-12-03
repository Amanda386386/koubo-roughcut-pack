#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从口播粗剪的 plan.json 生成抖音三件套字幕 lines.json（含黄词/英文/音效标记）。

依赖：jieba、Pillow（英文宽度估算）。用装了 jieba 的 Python 运行。

用法：
    python build_subs.py --plan plan.json --config pack.json -o lines.json

pack.json：
{
  "highlights": {"2": ["流程及费用"], "27": ["货物进出口"], "28": ["技术进出口","进出口代理"]},
  "sfx": ["8年","1000-2000","13%","货物进出口","技术进出口","进出口备案"],
  "en": {"1": "Many bosses in Shenzhen, Guangzhou and Beijing", "2": "..."},
  "no_split": {"10": {"fs": 88, "ml": 10, "mr": 10}}
}

输出每条：{start,end,text,si,en,enpx,sfx,pop}
  text 内 [[..]] 为黄词；en 为英文；enpx 为英文像素字号（长句自动缩）。
"""
import argparse
import json
import re
from pathlib import Path

import jieba
from PIL import Image, ImageDraw, ImageFont

SPLIT_RE = re.compile(r"[，。、；：！？,.;:!?]+")
CLEAN_CHARS = set('，。、；：！？""\'\'（）《》【】】「」『』,.;:!?()<>·—…~ ')
ASCII_RE = re.compile(r"^[\x00-\x7F]+$")
ASCII_W = 0.55
EN_FONT = "C:/Windows/Fonts/arialbi.ttf"
EN_BASE = 42
EN_MAXW = 940
MIN_SECONDS = 0.45


def cw(ch: str) -> float:
    return ASCII_W if ord(ch) < 128 else 1.0


def text_width(t: str) -> float:
    w, i = 0.0, 0
    while i < len(t):
        if t.startswith("[[", i):
            j = t.find("]]", i)
            if j < 0:
                w += sum(cw(c) for c in t[i:]); break
            i = j + 2
            continue
        w += cw(t[i]); i += 1
    return w


def visible_len(t: str) -> int:
    return len(t) - 4 * t.count("[[")


def clean(s: str) -> str:
    return "".join(ch for ch in s if ch not in CLEAN_CHARS)


def segment_units(text: str, kws):
    words = [w for w in jieba.cut(text) if w.strip()]
    units, pos = [], 0
    for w in words:
        units.append([w, pos, pos + len(w)])
        pos += len(w)

    out = []
    for tok, a, b in units:
        if tok == "+" and out and out[-1][2] == a:
            out[-1][0] += tok; out[-1][2] = b
        elif out and ASCII_RE.match(tok) and ASCII_RE.match(out[-1][0]) and out[-1][2] == a:
            out[-1][0] += tok; out[-1][2] = b
        else:
            out.append([tok, a, b])

    def merge_range(us, a, b):
        new, i = [], 0
        while i < len(us):
            tok, ua, ub = us[i]
            if ub <= a or ua >= b:
                new.append(us[i]); i += 1
            else:
                j = i
                while j < len(us) and us[j][1] < b:
                    j += 1
                aa, bb = us[i][1], us[j - 1][2]
                new.append([text[aa:bb], aa, bb])
                i = j
        return new

    ranges = []
    for kw in kws or []:
        if kw and kw in text:
            a = text.index(kw)
            ranges.append((a, a + len(kw)))
    for a, b in sorted(ranges):
        out = merge_range(out, a, b)

    return [[t, b - a, sum(cw(c) for c in t), a, b] for t, a, b in out]


def split_by_width(units, maxw: float):
    total = sum(u[2] for u in units)
    if total <= 0:
        return []
    if total <= maxw:
        return ["".join(u[0] for u in units)]
    n = int(total // maxw) + (1 if total % maxw else 0)
    targets = [k * total / n for k in range(1, n)]
    parts, cur, curw, ti = [], [], 0.0, 0
    for tok, vis, w, a, b in units:
        if cur and curw + w > maxw:
            parts.append("".join(cur)); cur, curw = [], 0.0
        if w > maxw and not cur:
            s = tok
            while text_width(s) > maxw and len(s) > 1:
                cut = 1
                while cut < len(s) and text_width(s[:cut + 1]) <= maxw:
                    cut += 1
                parts.append(s[:cut]); s = s[cut:]
            cur = [s]; curw = text_width(s)
            continue
        cur.append(tok); curw += w
        if ti < len(targets) and curw >= targets[ti] - 1e-9:
            parts.append("".join(cur)); cur, curw = [], 0.0; ti += 1
    if cur:
        parts.append("".join(cur))
    return [p for p in parts if p]


def split_en(text: str, weights):
    words = text.split()
    n = len(weights)
    if n == 0:
        return []
    if not words:
        return [""] * n
    total = sum(weights) or 1
    parts, idx, acc = [], 0, 0
    for k, w in enumerate(weights[:-1]):
        acc += w
        target = int(round(len(words) * acc / total))
        remaining = n - k - 1
        target = max(idx + 1, min(target, len(words) - remaining))
        parts.append(" ".join(words[idx:target]))
        idx = target
    parts.append(" ".join(words[idx:]))
    return parts


def fit_en_px(text: str, base: int = EN_BASE, maxw: int = EN_MAXW) -> int:
    if not text:
        return base
    font = ImageFont.truetype(EN_FONT, base)
    box = ImageDraw.Draw(Image.new("L", (10, 10))).textbbox((0, 0), text, font=font)
    w = box[2] - box[0]
    if w <= maxw:
        return base
    return max(26, int(base * maxw / w))


def int_keys(d):
    return {int(k): v for k, v in (d or {}).items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("-o", "--out", default="lines.json")
    ap.add_argument("--maxw", type=float, default=10.4, help="中文单行最大字宽（em）")
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text("utf-8-sig"))
    cfg = json.loads(Path(args.config).read_text("utf-8-sig")) if args.config else {}
    highlights = int_keys(cfg.get("highlights"))
    sfx_set = set(cfg.get("sfx") or [])
    en = int_keys(cfg.get("en"))
    no_split = int_keys(cfg.get("no_split"))

    # 成片是剪后时间轴再整体倍速（roughcut 默认 1.1），所以这里的时长和偏移都要除以倍速
    speed = float(plan.get("speed", 1.0) or 1.0)
    segs, sentences, chain = plan["segments"], plan["sentences"], plan["chain"]
    ranges, t0 = [], 0.0
    for seg in segs:
        dur = (seg["e"] - seg["s"]) / speed
        ranges.append((seg["s"], seg["e"], t0, t0 + dur))
        t0 += dur

    def map_lo(t):
        for s, e, o0, o1 in ranges:
            if t <= s:
                return o0
            if t <= e:
                return o0 + (t - s) / speed
        return ranges[-1][3]

    def map_hi(t):
        prev = 0.0
        for s, e, o0, o1 in ranges:
            if t <= s:
                return prev
            if t <= e:
                return o0 + (t - s) / speed
            prev = o1
        return ranges[-1][3]

    lines = []
    for i, (sent, ch) in enumerate(zip(sentences, chain), start=1):
        S, E = map_lo(ch["s"]), map_hi(ch["e"])
        if E <= S:
            E = S + 0.8
        kws = [k for k in highlights.get(i, []) if k]
        raw = sent.replace(" ", "")
        clauses = [c for c in (clean(c) for c in SPLIT_RE.split(raw)) if c]

        special = no_split.get(i)
        if special:
            chunks = [clean(raw)]
            for k in kws:
                if k in chunks[0]:
                    chunks[0] = chunks[0].replace(k, "[[" + k + "]]", 1)
        else:
            chunks = []
            for c in clauses:
                kw_c = [k for k in kws if k in c]
                units = segment_units(c, kw_c)
                if not units:
                    continue
                for s in split_by_width(units, args.maxw):
                    for k in kw_c:
                        if k in s:
                            s = s.replace(k, "[[" + k + "]]", 1)
                    chunks.append(s)

        if not chunks:
            continue
        en_text = en.get(i, "")
        en_parts = split_en(en_text, [visible_len(c) for c in chunks]) if en_text else [""] * len(chunks)
        total = sum(visible_len(c) for c in chunks) or 1
        cur, acc = S, 0
        for j, c in enumerate(chunks):
            acc += visible_len(c)
            end = S + (E - S) * acc / total
            if j == len(chunks) - 1:
                end = E
            item = {"start": round(cur, 2), "end": round(end, 2), "text": c, "si": i}
            if en_parts[j]:
                item["en"] = en_parts[j]
                item["enpx"] = fit_en_px(en_parts[j])
            if special:
                item.update(special)
            marked = re.findall(r"\[\[(.*?)\]\]", c)
            if any(m in sfx_set for m in marked):
                item["sfx"] = True
                item["pop"] = True
            lines.append(item)
            cur = end

    for k in range(len(lines) - 1):
        nxt = lines[k + 1]["start"]
        if lines[k]["end"] - lines[k]["start"] < MIN_SECONDS:
            lines[k]["end"] = round(min(lines[k]["start"] + MIN_SECONDS, nxt - 0.02), 2)

    Path(args.out).write_text(json.dumps(lines, ensure_ascii=False, indent=1), "utf-8")
    print(f"lines={len(lines)} en={sum(1 for x in lines if x.get('en'))} "
          f"sfx={sum(1 for x in lines if x.get('sfx'))} -> {args.out}")


if __name__ == "__main__":
    main()
