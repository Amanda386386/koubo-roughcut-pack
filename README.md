# 口播一站式（粗剪 + 三件套包装 → 剪映草稿）

把口播视频从素材一路做到成片草稿：**粗剪 → 核对 → 包装 → 剪映草稿**。插件注册技能 `koubo-roughcut-pack`。

## 流水线

1. **粗剪**：`roughcut.py --video ... --script ... --dry-run` 出方案，看 `粗剪报告.md` 校准，`--from-plan` 渲染（原分辨率/码率）。**默认整体倍速 1.1**（不变调），要原速加 `--speed 1.0`。
2. **关卡 A**：采用率 ≥90%、无半句重复、无 ≥3s 静默、尾音保留、码率对齐——不过不包装。
3. **包装**：标题/关键词 PNG → `build_subs.py` 出黄字+双语字幕数据 → `make_jianying_draft.py` 写 6 轨草稿。
4. **关卡 B**：草稿 6 轨齐全、黄字只标搜索词、英文在中文下方、音效不盖人声。

## 用法

在对话里说：

> 用 `koubo-roughcut-pack` 把这条口播做成剪映草稿。

准备：视频路径 + 口播稿；（可选）标题两行、三条关键词、是否双语/音效。

## 脚本

| 脚本 | 作用 |
|---|---|
| `roughcut.py` / `make_subtitles.py` / `environment.json` | 粗剪（识别、对齐、重录、气口、景别） |
| `render_overlay.py` | 标题/关键词 PNG（`--size` / `--left`） |
| `build_subs.py` | plan.json → lines.json（黄词 / 英文 / 音效标记） |
| `caption_ass.py` | 双语 ASS（预览） |
| `make_sfx_track.py` | 音效底轨 |
| `make_jianying_draft.py` | 分层剪映草稿 |

## 依赖

- `environment.json` 里配 ffmpeg/ffprobe/模型/python；该 python 需装 faster-whisper、jieba、Pillow、pyJianYingDraft、numpy。
- 烧录预览需要 ffmpeg。
- **换到另一台电脑**：见 [SETUP.md](SETUP.md)（装依赖、下模型、改路径、剪映草稿目录）。

## 限制

- 粗剪只做粗剪；花字/调色/局部变速另起流程。
- 剪映草稿是明文旧格式，11.x 打开会自动迁移加密；迁移后不要再用脚本改。
- 英文 `Work Sans ExtraBold Italic` 首次打开可能需要下载字体。
