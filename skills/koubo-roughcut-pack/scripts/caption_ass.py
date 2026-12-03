#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按「抖音口播三件套」风格生成 ASS 字幕（中文白/黄 + 英文小字）。

用法:
    python caption_ass.py lines.json -o captions.ass
    python caption_ass.py lines.json -o captions.ass --size 100 --margin-v 405
lines.json:
[
  {"start": 1.2, "end": 3.0, "text": "想在[[海南]][[注册]]能源公司",
   "en": "Want to register an energy company in Hainan", "enpx": 42},
  {"start": 3.1, "end": 5.4, "text": "顺LI的话[[15天]]左右", "fs": 88, "ml": 10, "mr": 10}
]

- [[...]] 内转黄色重点字（#F7EE0F）
- en 为英文副字幕；enpx 是英文像素字号（自动换算成 ASS 字号）
- fs/ml/mr 可单条覆盖字号/左右边距（超长整句一行时用）

字号换算：libass 在 Windows 有 0.75 倍 DPI 缩放（ASS 120 → 实际 90px），
所以想渲 75px 就传 --size 100。
"""
import argparse
import json
from pathlib import Path

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: DY,{font},{size},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},2,{ml},{mr},{mv},1
Style: EN,Arial,{en_size},&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,-1,0,0,100,100,0,0,1,5,2,2,{ml},0,{en_mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = int(t % 60)
    cs = int(round((t - int(t)) * 100))
    if cs == 100:
        s += 1
        cs = 0
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def mark_keywords(text: str, hi_color: str) -> str:
    out, i = [], 0
    while i < len(text):
        if text.startswith("[[", i):
            j = text.find("]]", i + 2)
            if j > 0:
                out.append("{\\c" + hi_color + "}" + text[i + 2:j] + "{\\c&HFFFFFF&}")
                i = j + 2
                continue
        out.append(text[i])
        i += 1
    return "".join(out).replace("\n", "\\N")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lines")
    ap.add_argument("-o", "--out", default="captions.ass")
    ap.add_argument("--font", default="Microsoft YaHei")
    ap.add_argument("--size", type=int, default=100)
    ap.add_argument("--outline", type=int, default=8)
    ap.add_argument("--shadow", type=int, default=2)
    ap.add_argument("--margin-left", type=int, default=110)
    ap.add_argument("--margin-right", type=int, default=0)
    ap.add_argument("--margin-v", type=int, default=405)
    ap.add_argument("--en-size", type=int, default=56)
    ap.add_argument("--en-mv", type=int, default=348)
    ap.add_argument("--en-x", type=int, default=595, help="英文绝对定位中线")
    ap.add_argument("--en-top", type=int, default=1500, help="英文绝对定位顶边（贴住中文底，默认距中文底约 6px）")
    ap.add_argument("--highlight", default="&H000FEEF7")
    args = ap.parse_args()

    lines = json.loads(Path(args.lines).read_text("utf-8-sig"))
    body = [HEADER.format(font=args.font, size=args.size, outline=args.outline,
                          shadow=args.shadow, ml=args.margin_left, mr=args.margin_right,
                          mv=args.margin_v, en_size=args.en_size, en_mv=args.en_mv)]
    n_en = 0
    for ln in lines:
        prefix = ""
        if ln.get("fs"):
            prefix += "{\\fs%d}" % int(ln["fs"])
        ml = int(ln.get("ml", 0))
        mr = int(ln.get("mr", 0))
        text = prefix + mark_keywords(ln["text"], args.highlight)
        body.append(f"Dialogue: 0,{ts(ln['start'])},{ts(ln['end'])},DY,,{ml},{mr},0,,{text}")
        if ln.get("en"):
            en_size = max(30, int(round(float(ln.get("enpx", 42)) / 0.75)))
            en = ln["en"].replace("\n", " ")
            body.append(f"Dialogue: 0,{ts(ln['start'])},{ts(ln['end'])},EN,,0,0,0,,"
                        f"{{\\an8\\pos({args.en_x},{args.en_top})\\fs{en_size}}}{en}")
            n_en += 1
    Path(args.out).write_text("\n".join(body) + "\n", encoding="utf-8")
    print("saved", args.out, len(lines), "cn,", n_en, "en")


if __name__ == "__main__":
    main()
