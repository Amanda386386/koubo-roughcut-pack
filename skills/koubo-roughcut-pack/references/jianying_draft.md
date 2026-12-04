# 剪映草稿交付（pyJianYingDraft）

本 skill 的最终交付优先做成**剪映草稿**（用户打开确认后自己导出），而不是只给烧录成片。

## 1. 引擎与格式

- 用 `pyJianYingDraft 0.3.1`（本机装在一个独立 venv 里，见下）。
- 它生成的是**明文旧格式草稿**（`draft_content.json` 是普通 JSON）。剪映 11.x 打开时会**自动迁移并加密**成 `Timelines/...` 结构。
- **迁移后不要再用脚本改它**，否则会和剪映的加密结构冲突；要改就重新生成草稿。
- 剪映运行中不要写草稿；先确认没有 `JianyingPro` 进程。

## 2. 草稿根目录

```
C:\Users\<用户>\AppData\Local\JianyingPro\User Data\Projects\com.lveditor.draft\
```

草稿列表由根目录的 `root_meta_info.json` 决定；每个草稿是一个子文件夹，至少包含：

- `draft_content.json`（时间线）
- `draft_meta_info.json`（id/路径/时长）
- `assets/`（本 skill 把 PNG、音效复制进来）

## 3. 轨道结构（本 skill）

从下到上：

| 轨道 | 类型 | 内容 |
|---|---|---|
| 口播底片 | video | 粗剪源片整段 |
| 顶部标题 | video | `title.png`（1080×1920 透明，整片常驻） |
| 左下关键词 | video | `keywords.png`（同上） |
| 字幕 | text | 中文逐条，白/黄按字符区间 |
| 英文字幕 | text | 英文逐条，小一号粗斜体 |
| 音效 | audio | ding/dong，落在重点行起点 |

## 4. 坐标与字号换算

- `ClipSettings.transform_x/transform_y` 单位是**半个画布**；
- **transform_y 负值 = 向下**（`-0.8` 是剪映默认字幕位置）；
  - 目标中心 y → `transform_y = -(y - H/2) / (H/2)`；
  - 中文中心 1470 → `-(1470-960)/960 = -0.531`
  - 中线 595 → `transform_x = (595-540)/540 = +0.102`
  - 英文默认**逐行贴底**：`英文顶 = 1470 + 这行中文字号/2 + 4`，再 `transform_y = -((英文顶 + en_px/2) - 960)/960`（`--en-gap` 可调间距，`--en-top` 可改回固定高度）
- 文本字号：`剪映 size ≈ 像素 / 10.5`（1080 宽画布，实测标定）。75px → 7.0；82px → 7.8；42px → 4.0；50px → 4.8。

## 5. 逐字符黄字（关键）

pyJianYingDraft 的 `TextSegment` 只写一个 `styles` 区间。要“部分字黄”，保存草稿后改 JSON：

```python
data = json.load(open("draft_content.json", encoding="utf-8"))
for t in data["tracks"]:
    if t["name"] != "字幕":      # 只改中文轨，别改英文轨
        continue
    for seg in t["segments"]:
        m = texts[seg["material_id"]]
        c = json.loads(m["content"])
        base = c["styles"][0]
        for a, b in ranges:       # 黄字字符区间
            s = json.loads(json.dumps(base))
            s["range"] = [a, b]
            s["fill"] = {"alpha": 1.0, "content": {"render_type": "solid",
                          "solid": {"alpha": 1.0, "color": [0.969, 0.933, 0.059]}}}
            c["styles"].append(s)
        m["content"] = json.dumps(c, ensure_ascii=False)
json.dump(data, open("draft_content.json", "w", encoding="utf-8"), ensure_ascii=False)
```

黄字颜色 `#F7EE0F` = `[0.969, 0.933, 0.059]`。

## 6. 英文字体

- 剪映内置字体枚举里最接近参考的是 **`WorkSans_BlackItalic` / `Work_Sans_ExtraBoldItalic`**（粗斜体无衬线）。
- 用 `TextSegment(..., font=d.FontType.Work_Sans_ExtraBoldItalic)`；剪映首次打开可能需要下载该字体，等它下完再导出。
- ASS 预览用本机 `Arial` Bold + Italic（`arialbi.ttf`）。

## 7. 注册到草稿列表

1. `draft_meta_info.json` 写入 `draft_id`（**必须是新 UUID**，pyJianYingDraft 有时会复用模板 id，导致和旧草稿撞 id）、`draft_fold_path`、`draft_root_path`、`draft_name`、`draft_duration`、`draft_timeline_materials_size`。
2. `root_meta_info.json` 的 `all_draft_store` 里删掉同名项再 insert 到最前，字段照抄现有条目（`draft_json_file`、`draft_timeline_materials_size`、`tm_duration` 等），最后更新 `draft_ids`。

## 8. 音效

- 数字 → ding，进出口类词 → dong；
- `AudioSegment(..., volume=0.18)`（源音效接近 0dBFS 时），落点=字幕起点；
- 一条音效轨即可，相邻片段 <0.45s 时顺延，避免重叠。

## 9. 常见坑

- 用 `MarginV` 摆英文字幕会被 libass/剪映算偏（英文跑到中文上面）→ ASS 里用 `\an8\pos(595,1500)`（顶部对齐、贴住中文底），剪映里按「中文底 + 4px」逐行算 transform_y。
- 草稿里的图片素材 `duration` 可能是 10800s 的默认值，用 `source_timerange` 控制显示长度即可。
- 草稿被浏览器/播放器占用时覆盖会失败；先写到新文件名再删旧改名。
- 迁移后的草稿 `draft_content.json` 是密文，脚本无法再读。

## 10. 每次剪辑新建草稿

- **一条视频一个草稿**，不要往旧草稿里堆：旧草稿保留原样，方便回溯和对比。
- 脚本默认名：`<视频名>_口播三件套_<YYYYMMDD-HHMM>`；同名已存在会自动加 `_2/_3`，**绝不覆盖**。
- 需要固定名字时用 `--name`，脚本仍会先保证唯一。

