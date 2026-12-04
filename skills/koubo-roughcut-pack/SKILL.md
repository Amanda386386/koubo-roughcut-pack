---
name: koubo-roughcut-pack
description: 口播视频一站式：拿到视频先做粗剪（去重录、删卡壳与长气口、保留句尾语气词、原分辨率原码率），核对通过后交给三件套包装（顶部标题 / 左下左对齐关键词 / 搜索关键词黄字 / 可选双语 / 数字与进出口词音效），最后直接交付存在剪映草稿里的成片。Use when the user hands over a talking-head video（可带口播稿）and wants the finished packaged result as a Jianying draft, or says "粗剪完直接包装出片".
---

# 口播一站式（粗剪 → 三件套包装 → 剪映草稿）

一句话：**视频进来，剪映草稿出去**。先用粗剪把素材对齐口播稿、去掉重录和长气口；核对通过后，再用三件套包装加标题、关键词、黄字字幕（可选英文与音效），最终写成分层剪映草稿。

```
素材视频 + 口播稿
   │
   ├─ 第 1 步 粗剪（粗剪规则、剪点表、报告）
   │      └─ 关卡 A：采用率/重录/气口/尾音/码率 全部通过
   │
   ├─ 第 2 步 三件套包装（标题 PNG、关键词 PNG、字幕黄字、可选中英双语/音效）
   │
   └─ 第 3 步 剪映草稿（6 轨分层）→ 交付
```

## 〇、输入与前置

| 输入 | 必需 | 说明 |
|---|---|---|
| 素材视频 | 是 | 单机位口播，一条长录（.mov/.mp4） |
| 口播稿 | 是 | .docx/.txt/.md；docx 默认取最长正文段 |
| 标题两行 / 三条关键词 | 否 | 不给就从口播稿提炼，先给用户确认 |
| 是否双语 / 是否音效 | 否 | 默认双语 + 数字/进出口词音效（B 模式） |

脚本统一用 `scripts/environment.json` 里的 python（已装 faster-whisper、jieba、Pillow、pyJianYingDraft、numpy）；ffmpeg/ffprobe/模型路径也在里面，换机器改这一处或设 `KOU_BO_*` 环境变量。

## 一、第 1 步：粗剪（必须做完再进包装）

### 1.1 出方案（不渲染）

```powershell
& "<environment.python>" -X utf8 "<skill>\scripts\roughcut.py" --video "<素材>" --script "<口播稿>" --dry-run
```

产出 `<素材名>_粗剪\`：`plan.json`、`剪点表.csv`、`粗剪报告.md`、`asr.json`。

### 1.2 校准（人工过一遍表）

逐条看 `粗剪报告.md` 的「台词匹配校准」：

- 采用率 < 90% 先别渲染；脚本在对齐率 < 75% 会直接报错。
- 识别结果和台词差太远 → 稿子取错段（`--paragraph all/N`）。
- 重录：确认丢掉的是更早那几次、保留最后一次。
- 「需要人工确认」的句子用 `--overrides` 钉到素材真实时间：

```json
{ "24": [122.2, 126.4], "32": [172.4, 176.6] }
```

### 1.3 渲染

```powershell
& "<environment.python>" -X utf8 "<skill>\scripts\roughcut.py" --from-plan "<素材名>_粗剪\plan.json"
```

默认两遍 ABR（对准原码率）；脚本会打印 ffprobe 实测值。

### 关卡 A：粗剪核对（不过不许包装）

- [ ] 分辨率、帧率 = 原素材；视频码率 ≈ 原素材。
- [ ] 时长 = Σ 剪点时长 ÷ 倍速（默认 1.1），缩短量能对上报告里的删除量。
- [ ] 同一句台词在 `剪点表.csv` 里只出现一次；**通听不能听到半句重复**。
- [ ] **任何 ≥3 秒的静默都没有了**；正常换气还在。
- [ ] 句尾「呢/啊/了/左右/大概/差不多」都在，数字没被剪成确切值。
- [ ] 抽 2–3 个切点看前后 0.3s：景别变了、人声没切到字。

任何一条不过，回到 `plan.json` 改 `--overrides` / 参数重渲染，**不要用字幕补**。

> 粗剪五条铁律的完整版（重录链、气口、尾音、景别、空档）见 `references/roughcut.md`。

## 二、第 2 步：三件套包装

### 2.1 先定文案

- 标题第 1 行：地域+身份（如「海南注册外贸公司」）
- 标题第 2 行：具体问题/流程（如「外贸公司注册流程及费用」）
- 三条关键词：地名+长尾业务词，**左对齐**
- 先给用户确认文案，再渲染。

### 2.2 出叠层 PNG

```powershell
& "<py>" "<skill>\scripts\render_overlay.py" title --text "海南危化证|上下游资质" --sizes "116,92" -o title.png
& "<py>" "<skill>\scripts\render_overlay.py" keywords --text "海南危化证上下游资质|危化证供应商资质|危化证运输方资质" --size 44 --left 90 -o keywords.png
```

`--sizes` 逐行给字号：两行标题里「海南危化证」那行给大一点（116）、另一行给 92，视觉上主次分明；不给就两行同一个字号。

### 2.3 出字幕数据（黄字 + 可选英文）

写 `pack.json`：每句的**搜索关键词**、音效词、英文。

```json
{
  "highlights": {"2": ["流程及费用"], "27": ["货物进出口"], "28": ["技术进出口","进出口代理"]},
  "sfx": ["8年","5年","1000-2000","13%","3%","3个","一周","2个股东","货物进出口","技术进出口","进出口代理","进出口权","出口退税","进出口备案"],
  "en": {"1": "Many bosses in Shenzhen, Guangzhou and Beijing", "2": "think it's costly and troublesome."},
  "no_split": {"10": {"fs": 88, "ml": 10, "mr": 10}}
}
```

```powershell
& "<py>" "<skill>\scripts\build_subs.py" --plan "<粗剪目录>\plan.json" --config pack.json --cn-px 82 --en-base 50 -o lines.json
```

黄字规则：**只标搜得到这条视频的词**（业务/地域长尾词）+ 数字；没有搜索价值就全白；一屏最多 2 处。

断句规则：**一个分句（逗号/句号之间）一条字幕**；分句太长（超过 `990 ÷ 中文字号` 个字）才断，断的时候不切关键词、不切引号里的话、不留 1–2 字的孤行，也不让「属/把/和/要」这类字打头。想要整句不断就把 `--grow` 调大（允许缩字号压成一行）。

### 2.4 出音效底（预览用）

```powershell
& "<py>" "<skill>\scripts\make_sfx_track.py" --lines lines.json --ding ding.wav --dong dong.wav --duration <成片秒数> -o sfx.wav
```

（`ding.wav`/`dong.wav` 可用现成素材；音量 0.18 起，不盖人声。）

### 2.5 直接写剪映草稿（主交付）

```powershell
& "<py>" "<skill>\scripts\make_jianying_draft.py" `
  --video "<粗剪目录>\<素材名>_粗剪.mp4" `
  --title title.png --keywords keywords.png --lines lines.json `
  --sfx-ding ding.wav --sfx-dong dong.wav
```

**每条新视频都新建草稿**：省略 `--name` 时默认叫 `<视频名>_口播三件套_<日期时间>`；同名已存在会自动加 `_2/_3`，**绝不覆盖或复用旧草稿**。一次剪辑对应一个草稿，不要往旧草稿里堆。

轨道：`口播底片 / 顶部标题 / 左下关键词 / 字幕 / 英文字幕 / 音效`；黄字按字符区间写进 content.styles。细节见 `references/jianying_draft.md`。

### 2.6 可选：烧录一份 MP4 预览

```powershell
& "<py>" "<skill>\scripts\caption_ass.py" lines.json -o captions.ass --size 100 --margin-v 405
ffmpeg -y -i "<粗剪.mp4>" -i title.png -i keywords.png -i sfx.wav `
  -filter_complex "[0:v][1:v]overlay=0:0[a];[a][2:v]overlay=0:0[b];[b]ass=captions.ass[v];[0:a][3:a]amix=inputs=2:duration=first:normalize=0[m];[m]loudnorm=I=-14:TP=-1.5:LRA=4[am]" `
  -map "[v]" -map "[am]" -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 44100 -movflags +faststart preview.mp4
```

## 三、关卡 B：交付前核对

- [ ] 剪映草稿在草稿列表里，6 条轨道齐全（底片/标题/关键词/字幕/英文字幕/音效）。
- [ ] 黄字只落在搜索关键词上，没有关键词的行全白。
- [ ] 英文紧贴中文下方（逐行算：中文底 + 4px，中文大字号的行走低一点）、小一号粗斜体，不挡左下关键词。
- [ ] 音效只落在数字/进出口词，数量 ≤20，不盖人声。
- [ ] 粗剪成片的码率/分辨率没被包装改动（包装只叠字，不重切画面）。
- [ ] 预览 MP4 若有：-14~-15 LUFS、TP ≤ -1.0dB。

## 四、参数速查

| 阶段 | 参数 | 默认 | 什么时候改 |
|---|---|---|---|
| 粗剪 | `--gap-cut` | 0.5 | 气口多→0.45；想稳→0.6 |
| 粗剪 | `--keep-sentence` | 0.12 | 断句太赶→0.2–0.3 |
| 粗剪 | `--zoom-cycle` | 1.0,1.09 | 太跳→1.0,1.05 |
| 粗剪 | `--speed` | **1.1** | 本作者口播默认 1.1（不变调）；要原速用 1.0，还想更紧→1.15 |
| 粗剪 | `--overrides` | 无 | 报告里「需要人工确认」的句子 |
| 包装 | `--cn-size`（中文字幕） | 75px | 本作者口播用 **82**；再大→88（一行能放的字会变少） |
| 包装 | `--cn-px`（build_subs） | 跟 `--cn-size` 一致 | 它决定「一行最多几个字」，要跟字幕字号对齐 |
| 包装 | `--grow` / `--min-px`（build_subs） | 1.15 / 70 | 想让长分句别断行→调大 grow；不想缩太小→调高 min-px |
| 包装 | `--en-base`（build_subs） | 42 | 英文基准字号，本作者口播用 **50** |
| 包装 | `--en-top` / `--en-gap` | 自动 / 4px | 默认每行英文贴着自己那行中文底；要固定高度才给 `--en-top` |
| 包装 | `--sizes`（标题） | 按行同字号 | 两行标题分主次，如 `"116,92"` |
| 包装 | `--left`（关键词） | 90 | 往左/右挪 |
| 包装 | 黄字表 | 按句 | 用户点名要/不要标黄 |
| 包装 | `--en-font` | Work_Sans_ExtraBoldItalic | 换英文粗斜体 |

## 五、不要做

- 粗剪阶段不加字幕/花字/调色/BGM/音效，不做局部变速。
- 不把句尾语气词、「左右」这类模糊限定词当废字剪掉。
- 不用字幕或补画面掩盖粗剪的尾音缺失、半句重复——回 `plan.json` 改切点。
- 包装阶段不改粗剪的画面与时长；黄字不标没搜索价值的词。
- 剪映草稿迁移加密后不要再用脚本改它。

## 六、文件

- `scripts/roughcut.py`、`scripts/make_subtitles.py`、`scripts/environment.json`：粗剪
- `scripts/render_overlay.py`：标题/关键词 PNG（`--size`/`--left`）
- `scripts/build_subs.py`：plan.json → lines.json（黄词/英文/音效标记）
- `scripts/caption_ass.py`：双语 ASS（预览用）
- `scripts/make_sfx_track.py`：音效底轨
- `scripts/make_jianying_draft.py`：分层剪映草稿
- `references/roughcut.md`：粗剪五条铁律完整版
- `references/style_dna.json`：版式实测值
- `references/jianying_draft.md`：剪映草稿结构与逐字符黄字
- `references/frame_refs/`：参考帧
