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
from itertools import combinations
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


QUOTE_PAIRS = [("“", "”"), ("‘", "’"), ("「", "」"), ("『", "』"), ("（", "）"),
               ("(", ")"), ("《", "》"), ('"', '"'), ("'", "'")]
# 这些字打头不适合另起一行（介词/连词/虚词），断句时避开
BAD_LINE_START = set("属于和把在给由就才都也的是为对跟与从向被让使")
# 这些字结尾时不能断（「属不 / 属于」这种），断在它们后面很别扭
BAD_LINE_END = set("不很最更太都也还就又再才只正刚已未没的着过属是和把在对跟与为将被")


def quote_spans(text: str):
    spans = []
    for op, cl in QUOTE_PAIRS:
        i = text.find(op)
        while i >= 0:
            j = text.find(cl, i + 1)
            if j < 0:
                break
            spans.append((i, j + 1))
            i = text.find(op, j + 1)
    return spans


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
    # 引号里的人话整段不切，避免「别小看“以公司 / 主体申请”这句」这种断法
    ranges.extend(quote_spans(text))
    for a, b in sorted(ranges):
        out = merge_range(out, a, b)

    return [[t, b - a, sum(cw(c) for c in t), a, b] for t, a, b in out]


def split_by_width(units, maxw: float):
    """按词边界把一句话切成 1~4 行：尽量均衡、不切关键词/引号、不留 1-2 字的孤行。"""
    n = len(units)
    if n <= 1:
        return ["".join(u[0] for u in units)]
    widths = [u[2] for u in units]
    wtot = sum(widths)
    if wtot <= maxw:
        return ["".join(u[0] for u in units)]

    def score_line(start, end, target):
        w = sum(widths[start:end])
        head = units[start][0][0] if units[start][0] else ""
        tail = units[end - 1][0][-1] if units[end - 1][0] else ""
        sc = 0.0
        if w > maxw * 1.001:
            sc += (w - maxw) * 8
        if w < 3:
            sc += 3.0
        if head in BAD_LINE_START:
            sc += 1.5
        if tail in BAD_LINE_END and len(units[end - 1][0]) == 1:
            sc += 3.0
        sc += 0.45 * abs(w - target)
        return sc

    best = None
    for k in range(2, min(4, n) + 1):
        target = wtot / k
        for cuts in combinations(range(1, n), k - 1):
            idx = list(cuts) + [n]
            sc, start, parts = 0.6 * (k - 2), 0, []
            for end in idx:
                sc += score_line(start, end, target)
                parts.append("".join(u[0] for u in units[start:end]))
                start = end
            if best is None or sc < best[0]:
                best = (sc, parts)
    return best[1] if best else ["".join(u[0] for u in units)]


def split_en(text: str, weights):
    # 单独的破折号不是词，去掉，否则会被分到某一行、变成一条只有「-」的英文字幕
    words = [w for w in text.split() if w.strip("—–-")]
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
    # 别让一行英文以 and/the/plus 这类词结尾，往下一行挪
    dangling = {"and", "or", "plus", "to", "of", "for", "with", "by", "from", "in", "on", "at",
                "as", "but", "so", "that", "the", "a", "an", "its", "their", "your", "our"}
    for i in range(len(parts) - 1):
        ws = parts[i].split()
        if len(ws) > 1 and ws[-1].lower().strip(",.") in dangling:
            parts[i] = " ".join(ws[:-1])
            parts[i + 1] = ws[-1] + " " + parts[i + 1]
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
    ap.add_argument("--maxw", type=float, default=None,
                    help="中文单行最大字宽（em）；不给就按 --cn-px 和 990px 可用宽度算")
    ap.add_argument("--cn-px", type=int, default=75, help="中文字幕基准像素字号，默认 75")
    ap.add_argument("--min-px", type=int, default=70, help="为把一整个分句放一行，允许缩到的最小字号")
    ap.add_argument("--grow", type=float, default=1.15,
                    help="分句宽度超过 maxw 多少倍以内仍用缩字号压成一行（超过才断行）")
    ap.add_argument("--en-base", type=int, default=42, help="英文基准像素字号，默认 42")
    args = ap.parse_args()
    if not args.maxw:
        args.maxw = 990.0 / args.cn_px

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
        cnpx = []
        if special:
            chunks = [clean(raw)]
            for k in kws:
                if k in chunks[0]:
                    chunks[0] = chunks[0].replace(k, "[[" + k + "]]", 1)
            cnpx = [None]
        else:
            chunks = []
            for c in clauses:
                kw_c = [k for k in kws if k in c]
                units = segment_units(c, kw_c)
                if not units:
                    continue
                w = sum(u[2] for u in units)
                # 整句尽量一行：放不下就小幅缩字号（不低于 min_px），实在放不下才按词切开
                if w <= args.maxw:
                    parts = [("".join(u[0] for u in units), args.cn_px)]
                elif 990.0 / w >= args.min_px and w <= args.maxw * args.grow:
                    parts = [("".join(u[0] for u in units), int(990.0 / w))]
                else:
                    parts = []
                    for s in split_by_width(units, args.maxw):
                        pw = text_width(s)
                        px = args.cn_px if pw <= args.maxw else max(args.min_px, int(990.0 / pw))
                        parts.append((s, px))
                for s, px in parts:
                    for k in kw_c:
                        if k in s:
                            s = s.replace(k, "[[" + k + "]]", 1)
                    chunks.append(s)
                    if px and px != args.cn_px:
                        cnpx.append(px)
                    else:
                        cnpx.append(None)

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
            if j < len(cnpx) and cnpx[j]:
                item["cnpx"] = cnpx[j]
            if en_parts[j]:
                item["en"] = en_parts[j]
                item["enpx"] = fit_en_px(en_parts[j], base=args.en_base)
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
