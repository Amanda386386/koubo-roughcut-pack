# -*- coding: utf-8 -*-
"""把口播三件套写进剪映草稿（分层可编辑）。

依赖：pyJianYingDraft 0.3.1。

用法：
    python make_jianying_draft.py --video src.mp4 --title title.png --keywords keywords.png \
        --lines lines.json --sfx-ding ding.wav --sfx-dong dong.wav [--name "片名"]

每次运行都新建一个草稿：省略 --name 时按「视频名_口播三件套_日期时间」自动命名；
同名草稿已存在时自动加序号（_2、_3…），**绝不覆盖或复用旧草稿**。

轨道：口播底片 / 顶部标题 / 左下关键词 / 字幕 / 英文字幕 / 音效
- 中文字幕 75px（剪映 size 7.0），中线 595、中心 1470
- 英文字幕 42px（size≈px/10.5），顶边 1510（贴中文底约 6px），字体 Work Sans ExtraBold Italic
- 黄字按字符区间写入 content.styles；数字/进出口行加音效 + 轻微放大
"""
import argparse
import json
import os
import shutil
import time
import uuid
from datetime import datetime

import pyJianYingDraft as d

US = 1_000_000
YELLOW = [0.969, 0.933, 0.059]
DEFAULT_ROOT = os.path.join(os.environ["LOCALAPPDATA"],
                            r"JianyingPro\User Data\Projects\com.lveditor.draft")


def parse_marks(text):
    plain, ranges, i = "", [], 0
    while i < len(text):
        if text.startswith("[[", i):
            j = text.find("]]", i + 2)
            if j > 0:
                ranges.append((len(plain), len(plain) + (j - i - 2)))
                plain += text[i + 2:j]
                i = j + 2
                continue
        plain += text[i]
        i += 1
    return plain, ranges


def tr(start, dur):
    a = int(round(start * US))
    b = int(round((start + dur) * US))
    return d.Timerange(a, b - a)


def unique_draft_name(root, base):
    """同名草稿已存在时自动加序号，保证每次都是新草稿。"""
    name, i = base, 2
    while os.path.exists(os.path.join(root, name)):
        name = f"{base}_{i}"
        i += 1
    return name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--name", default=None,
                    help="草稿名；省略则按「视频名_口播三件套_日期时间」自动生成，同名自动加序号")
    ap.add_argument("--video", required=True)
    ap.add_argument("--title", default=None, help="顶部标题 PNG")
    ap.add_argument("--keywords", default=None, help="左下关键词 PNG")
    ap.add_argument("--lines", required=True)
    ap.add_argument("--sfx-ding", default=None)
    ap.add_argument("--sfx-dong", default=None)
    ap.add_argument("--en-font", default="Work_Sans_ExtraBoldItalic")
    ap.add_argument("--cn-size", type=float, default=75.0, help="中文字幕像素字号（默认 75）")
    ap.add_argument("--en-top", type=float, default=None,
                    help="英文顶边 y；不给就按每行中文实际字号自动贴底（推荐）")
    ap.add_argument("--en-gap", type=float, default=4.0,
                    help="自动贴底时英文顶边与中文底边的间距（px，默认 4）")
    ap.add_argument("--sfx-volume", type=float, default=0.18)
    args = ap.parse_args()

    lines = json.load(open(args.lines, encoding="utf-8"))
    stem = os.path.splitext(os.path.basename(args.video))[0]
    base = args.name or f"{stem}_口播三件套_{datetime.now():%Y%m%d-%H%M}"
    draft_name = unique_draft_name(args.root, base)
    folder = d.DraftFolder(args.root)
    script = folder.create_draft(draft_name, 1080, 1920, 30, allow_replace=True)
    draft_dir = os.path.join(args.root, draft_name)
    assets = os.path.join(draft_dir, "assets")
    os.makedirs(assets, exist_ok=True)

    for src, fn in [(args.title, "title.png"), (args.keywords, "keywords.png"),
                    (args.sfx_ding, "ding.wav"), (args.sfx_dong, "dong.wav")]:
        if src:
            shutil.copy2(src, os.path.join(assets, fn))

    vm = d.VideoMaterial(args.video)
    script.add_material(vm)
    dur_us = vm.duration
    t_video = script.append_track(d.TrackSpec(d.TrackType.video, "口播底片"))
    script.add_segment(d.VideoSegment(vm, d.Timerange(0, dur_us)), t_video)

    for fn, track_name in [("title.png", "顶部标题"), ("keywords.png", "左下关键词")]:
        p = os.path.join(assets, fn)
        if not os.path.exists(p):
            continue
        mat = d.VideoMaterial(p)
        script.add_material(mat)
        track = script.append_track(d.TrackSpec(d.TrackType.video, track_name))
        script.add_segment(d.VideoSegment(mat, d.Timerange(0, dur_us),
                                          source_timerange=d.Timerange(0, dur_us), volume=0.0), track)

    t_sub = script.append_track(d.TrackSpec(d.TrackType.text, "字幕"))
    cn_px = float(args.cn_size)
    base_style = d.TextStyle(size=cn_px / 10.5, bold=True, color=(1.0, 1.0, 1.0), align=1)
    border = d.TextBorder(color=(0.0, 0.0, 0.0), width=40.0)
    clip_x = 55.0 / 540.0
    clip_y = -510.0 / 960.0
    meta = []
    for ln in lines:
        plain, ranges = parse_marks(ln["text"])
        dur = max(0.2, ln["end"] - ln["start"])
        if ln.get("fs"):
            style = d.TextStyle(size=6.3, bold=True, color=(1.0, 1.0, 1.0), align=1)
            cs = d.ClipSettings(transform_x=0.0, transform_y=clip_y)
        else:
            px = float(ln.get("cnpx") or cn_px)
            style = base_style if abs(px - cn_px) < 0.5 else d.TextStyle(
                size=px / 10.5, bold=True, color=(1.0, 1.0, 1.0), align=1)
            cs = d.ClipSettings(transform_x=clip_x, transform_y=clip_y)
        seg = d.TextSegment(plain, tr(ln["start"], dur), style=style, border=border, clip_settings=cs)
        if ln.get("pop"):
            seg.add_animation(d.TextIntro.轻微放大, duration="0.3s")
        script.add_segment(seg, t_sub)
        meta.append((int(round(ln["start"] * US)), ranges))

    t_en = script.append_track(d.TrackSpec(d.TrackType.text, "英文字幕"))
    en_border = d.TextBorder(color=(0.0, 0.0, 0.0), width=30.0)
    # 英文字幕贴着中文底：默认按每行中文实际字号算，中文大的行英文也相应下移一点，
    # 这样不管中文这行是 82 还是 76，英文都紧贴、又不会压到中文上。
    cn_center = 960.0 + 510.0  # clip_y = -510/960 对应的中文中心 y
    fixed_top = args.en_top
    gap = float(args.en_gap)
    for ln in lines:
        en = ln.get("en")
        if not en:
            continue
        dur = max(0.2, ln["end"] - ln["start"])
        en_px = float(ln.get("enpx", 42))
        cn_px_line = float(ln.get("cnpx") or cn_px)
        en_top = fixed_top if fixed_top is not None else cn_center + cn_px_line / 2.0 + gap
        en_style = d.TextStyle(size=max(2.4, en_px / 10.5), color=(1.0, 1.0, 1.0), align=1)
        en_y = -((en_top + en_px / 2.0) - 960.0) / 960.0
        seg = d.TextSegment(en, tr(ln["start"], dur), style=en_style, border=en_border,
                            font=getattr(d.FontType, args.en_font),
                            clip_settings=d.ClipSettings(transform_x=clip_x, transform_y=en_y))
        script.add_segment(seg, t_en)

    if args.sfx_ding:
        t_sfx = script.append_track(d.TrackSpec(d.TrackType.audio, "音效"))
        mats = {}
        for fn in ("ding.wav", "dong.wav"):
            p = os.path.join(assets, fn)
            if os.path.exists(p):
                mats[fn] = d.AudioMaterial(p)
                script.add_material(mats[fn])
        for ln in lines:
            if not ln.get("sfx"):
                continue
            mat = mats.get("dong.wav") or mats.get("ding.wav")
            sdur = min(mat.duration / US, 0.45)
            script.add_segment(d.AudioSegment(mat, tr(ln["start"], sdur),
                                             source_timerange=d.Timerange(0, int(sdur * US)),
                                             volume=args.sfx_volume), t_sfx)

    script.save()

    # 黄字：只改中文字幕轨
    cp = os.path.join(draft_dir, "draft_content.json")
    data = json.load(open(cp, encoding="utf-8"))
    by_start = {s: rs for s, rs in meta}
    texts = {m["id"]: m for m in data["materials"]["texts"]}
    for t in data["tracks"]:
        if t.get("type") != "text" or t.get("name") != "字幕":
            continue
        for seg in t.get("segments", []):
            rs = by_start.get(seg.get("target_timerange", {}).get("start"))
            mid = seg.get("material_id")
            if not rs or mid not in texts:
                continue
            m = texts[mid]
            c = json.loads(m["content"])
            base = c["styles"][0]
            for a, b in rs:
                s = json.loads(json.dumps(base))
                s["range"] = [a, b]
                s["fill"] = {"alpha": 1.0, "content": {"render_type": "solid",
                                                       "solid": {"alpha": 1.0, "color": YELLOW}}}
                c["styles"].append(s)
            m["content"] = json.dumps(c, ensure_ascii=False)
    json.dump(data, open(cp, "w", encoding="utf-8"), ensure_ascii=False)

    # 注册
    mp = os.path.join(draft_dir, "draft_meta_info.json")
    dm = json.loads(open(mp, encoding="utf-8-sig").read())
    draft_id = str(uuid.uuid4()).upper()
    dm.update({"draft_id": draft_id, "draft_fold_path": draft_dir.replace("\\", "/"),
               "draft_root_path": args.root.replace("\\", "/"), "draft_name": draft_name,
               "draft_duration": dur_us, "draft_timeline_materials_size": os.path.getsize(cp)})
    json.dump(dm, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent="\t")

    rmp = os.path.join(args.root, "root_meta_info.json")
    root = json.loads(open(rmp, encoding="utf-8-sig").read())
    store = root["all_draft_store"]
    store[:] = [x for x in store if x.get("draft_name") != draft_name]
    now = int(time.time() * 1e6)
    store.insert(0, {
        "cloud_draft_cover": False, "cloud_draft_sync": False,
        "draft_cloud_last_action_download": False, "draft_cloud_purchase_info": "",
        "draft_cloud_template_id": "", "draft_cloud_tutorial_info": "",
        "draft_cloud_videocut_purchase_info": "", "draft_cover": "",
        "draft_fold_path": draft_dir.replace("\\", "/"), "draft_id": draft_id,
        "draft_is_ai_shorts": False, "draft_is_cloud_temp_draft": False,
        "draft_is_infinite_canvas_draft": False, "draft_is_invisible": False,
        "draft_is_pippit_draft": False, "draft_is_web_article_video": False,
        "draft_json_file": os.path.join(draft_dir, "draft_content.json").replace("\\", "/"),
        "draft_name": draft_name, "draft_new_version": "",
        "draft_root_path": args.root.replace("\\", "/"),
        "draft_timeline_materials_size": os.path.getsize(cp), "draft_type": "",
        "draft_web_article_video_enter_from": "", "pippit_avatar_url": "",
        "pippit_extra_info": "", "pippit_id": "", "pippit_user_name": "",
        "streaming_edit_draft_ready": True, "tm_draft_cloud_completed": "",
        "tm_draft_cloud_entry_id": 0, "tm_draft_cloud_modified": 0,
        "tm_draft_cloud_parent_entry_id": 0, "tm_draft_cloud_space_id": 0,
        "tm_draft_cloud_user_id": 0, "tm_draft_create": now, "tm_draft_modified": now,
        "tm_draft_removed": 0, "tm_duration": int(dur_us),
    })
    root["draft_ids"] = len(store)
    json.dump(root, open(rmp, "w", encoding="utf-8"), ensure_ascii=False)
    print(json.dumps({"draft": draft_dir, "duration": dur_us / US,
                      "subs": len(lines), "drafts": len(store)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
