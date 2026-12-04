#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""渲染「抖音口播三件套」的顶部标题 + 左下角关键词透明叠层（1080×1920）。

用法:
    python render_overlay.py title    -o title.png
    python render_overlay.py keywords -o keywords.png
    python render_overlay.py keywords --text "A|B|C" --size 44 --left 90 -o keywords.png
    python render_overlay.py title --text "海南注册外贸公司|外贸公司注册流程及费用" -o title.png

- 标题两行：第一行暖色（白+品红+黄+蓝投影），第二行冷色（白黄渐变+蓝+青发光）
- 关键词三行：浅蓝渐变+深蓝描边+青发光；`--left` 左对齐（推荐）
- 字号按文案自动缩，保证不超出 1080 画布
"""
import argparse

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
SS = 3  # 超采样倍数
PAD = 40  # 每边透明留白（1x 像素）

STYLE = {
    "title": {
        "font": "C:/Windows/Fonts/msyhbd.ttc",
        "size": 98,
        "line_centers": [(540, 234), (540, 388)],
        "lines": [
            {
                "fill": "#FFFFFF",
                "gradient": None,
                "rings": [
                    {"color": "#FFE500", "width": 20},
                    {"color": "#E4007F", "width": 11},
                ],
                "glow": None,
                "shadow": {"color": "#4C7FE0", "dx": 5, "dy": 6, "blur": 0, "alpha": 255},
            },
            {
                "fill": "#FFFFFF",
                "gradient": ["#FFFFFF", "#FFF400"],
                "rings": [{"color": "#1E6BE6", "width": 10}],
                "glow": {"color": "#5FD7C8", "width": 15, "blur": 9, "alpha": 210},
                "shadow": None,
            },
        ],
    },
    "keywords": {
        "font": "C:/Windows/Fonts/msyhbd.ttc",
        "size": 44,
        "line_centers": [(398, 1618), (398, 1686), (398, 1754)],
        "lines": [
            {
                "fill": "#BFE9FF",
                "gradient": ["#D8F4FF", "#7FB4E8"],
                "rings": [
                    {"color": "#1A50AF", "width": 11},
                    {"color": "#FFFFFF", "width": 3},
                ],
                "glow": {"color": "#5FD7C8", "width": 13, "blur": 8, "alpha": 190},
                "shadow": None,
            }
        ],
    },
}

DEFAULT_TEXT = {
    "title": ["海南注册外贸公司", "外贸公司注册流程及费用"],
    "keywords": ["海南注册外贸公司流程", "海南外贸公司注册多少钱", "海南进出口权代办"],
}


def rgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def vgradient(w, h, top, bottom):
    h = max(1, h)
    img = Image.new("RGB", (w, h))
    t, b = rgb(top), rgb(bottom)
    px = img.load()
    for y in range(h):
        f = y / max(1, h - 1)
        c = tuple(int(t[i] + (b[i] - t[i]) * f) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def text_px(text, size, font_path):
    font = ImageFont.truetype(font_path, size * SS)
    box = ImageDraw.Draw(Image.new("L", (10, 10))).textbbox((0, 0), text, font=font)
    return (box[2] - box[0]) / SS


def fit_common(texts, base, max_px, font_path):
    size = base
    while size > 20 and any(text_px(t, size, font_path) > max_px for t in texts):
        size -= 1
    return size


def render_line(text, center, spec, font_path, size):
    """把一行字画进局部画布，返回 (rgba_image, 左上角坐标)。"""
    font = ImageFont.truetype(font_path, size * SS)
    probe = Image.new("L", (10, 10))
    box = ImageDraw.Draw(probe).textbbox((0, 0), text, font=font)
    pad = PAD * SS
    w = (box[2] - box[0]) + pad * 2
    h = (box[3] - box[1]) + pad * 2
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    org = (pad - box[0], pad - box[1])

    if spec.get("glow"):
        g = spec["glow"]
        gg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(gg).text(org, text, font=font, fill=rgb(g["color"]) + (255,),
                                stroke_width=int(g["width"] * SS),
                                stroke_fill=rgb(g["color"]) + (255,))
        alpha = gg.split()[3].filter(ImageFilter.GaussianBlur(g["blur"] * SS))
        gg.putalpha(alpha.point(lambda v: int(v * g.get("alpha", 200) / 255)))
        canvas.alpha_composite(gg)

    if spec.get("shadow"):
        s = spec["shadow"]
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((org[0] + s["dx"] * SS, org[1] + s["dy"] * SS), text,
                                font=font, fill=rgb(s["color"]) + (255,))
        if s.get("blur"):
            sh = sh.filter(ImageFilter.GaussianBlur(s["blur"] * SS))
        canvas.alpha_composite(sh)

    for ring in spec["rings"]:
        ImageDraw.Draw(canvas).text(org, text, font=font, fill=rgb(ring["color"]) + (255,),
                                    stroke_width=int(ring["width"] * SS),
                                    stroke_fill=rgb(ring["color"]) + (255,))

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(org, text, font=font, fill=255)
    if spec.get("gradient"):
        fill = vgradient(w, box[3] - box[1] + pad, spec["gradient"][0], spec["gradient"][1]).resize((w, h))
        fill = fill.convert("RGBA")
        fill.putalpha(mask)
        canvas.alpha_composite(fill)
    else:
        solid = Image.new("RGBA", (w, h), rgb(spec["fill"]) + (255,))
        solid.putalpha(mask)
        canvas.alpha_composite(solid)

    small = canvas.resize((w // SS, h // SS), Image.LANCZOS)
    left = center[0] - small.width // 2
    top = center[1] - small.height // 2
    return small, (left, top)


def build(kind, texts, font_path, out_path, size_override=None, left_x=None, sizes=None):
    cfg = STYLE[kind]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base = size_override or cfg["size"]
    max_px = 990.0 if kind == "title" else 960.0
    if sizes:
        # 每行一个基准字号（如「海南危化证」140、副句 76），仍按画布宽度逐行自动缩
        per = (list(sizes) + [base] * len(texts))[:len(texts)]
        line_sizes = []
        for text, b in zip(texts, per):
            s = int(b)
            while s > 20 and text_px(text, s, font_path) > max_px:
                s -= 1
            line_sizes.append(s)
    else:
        line_sizes = [fit_common(texts, base, max_px, font_path)] * len(texts)
    for i, text in enumerate(texts):
        spec = cfg["lines"][0] if kind == "keywords" else cfg["lines"][min(i, len(cfg["lines"]) - 1)]
        size = line_sizes[i]
        if left_x is not None:
            part, _ = render_line(text, (0, 0), spec, font_path, size)
            dest = (left_x - PAD, cfg["line_centers"][i][1] - part.height // 2)
        else:
            part, pos = render_line(text, cfg["line_centers"][i], spec, font_path, size)
            dest = (max(0, pos[0]), max(0, pos[1]))
        img.alpha_composite(part, dest=dest)
    img.save(out_path)
    print("saved", out_path, img.size, "sizes", line_sizes, "left", left_x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["title", "keywords"])
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--text", default=None, help="用 | 分隔的多行文本")
    ap.add_argument("--font", default=None)
    ap.add_argument("--size", type=int, default=None, help="基准字号（会按宽度自动缩）")
    ap.add_argument("--sizes", default=None,
                    help="逐行字号，逗号分隔，如 \"138,76\"；缺省行沿用 --size")
    ap.add_argument("--left", type=int, default=None, help="左对齐时墨迹左边界 x（关键词必用）")
    args = ap.parse_args()
    texts = args.text.split("|") if args.text else DEFAULT_TEXT[args.kind]
    font = args.font or STYLE[args.kind]["font"]
    out = args.out or f"{args.kind}.png"
    sizes = [int(x) for x in args.sizes.split(",")] if args.sizes else None
    build(args.kind, texts, font, out, args.size, args.left, sizes)


if __name__ == "__main__":
    main()
