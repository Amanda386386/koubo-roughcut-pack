# 换机安装（在另一台电脑上用 `koubo-roughcut-pack`）

技能本身是 DSH 插件，代码全在仓库里；能不能跑起来取决于本机的 **Python 依赖、ffmpeg、ASR 模型、剪映**。

## 0. 需要先装的东西

| 组件 | 用途 | 备注 |
|---|---|---|
| DeepSeek Harness（DSH） | 跑插件和技能 | 版本别太旧，需要插件管理器 |
| Git | clone 仓库 | 或直接下 zip |
| Python 3.11/3.12 | 跑脚本 | 建议单独建 venv |
| ffmpeg + ffprobe | 粗剪/合片 | 任意较新版本即可 |
| faster-whisper 模型 `large-v3` | 口播识别 | 约 3GB，见第 3 步 |
| 剪映（JianyingPro） | 打开/导出草稿 | 11.x 可打开明文旧格式草稿并自动迁移 |

## 1. 拿代码

```powershell
git clone https://github.com/Amanda386386/koubo-roughcut-pack.git
```

## 2. 装成 DSH 插件

两种装法：

**A. 从 npm 装（推荐，更新方便）**——先按 [PUBLISH.md](PUBLISH.md) 把包发到 npm。
DSH → **设置 → 插件 → 添加插件**，填包名 `dsh-koubo-roughcut-pack` 即可；以后发新版本在插件页更新。

**B. 本地目录装**——DSH → **设置 → 插件 → 添加插件（Add plugin）→ 选择本地目录**，选 `koubo-roughcut-pack` 这个文件夹。
装好后技能列表里应出现 `koubo-roughcut-pack`（中文名「口播粗剪与三件套包装」）。

> 也可以让 DSH 里的 agent 用插件管理器的 `install_bundle`，target 填目录绝对路径或 npm 包名。

## 3. 准备 Python 依赖

```powershell
cd koubo-roughcut-pack
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install faster-whisper jieba pillow pyJianYingDraft==0.3.1 numpy
```

- `faster-whisper`：识别（建议 CPU int8 也能跑）
- `jieba` + `pillow`：字幕断行与叠层
- `pyJianYingDraft==0.3.1`：写剪映草稿
- `numpy`：音效底轨

## 4. 准备 ASR 模型

二选一：

```powershell
# A. 用 huggingface 下（需要能访问）
huggingface-cli download Systran/faster-whisper-large-v3 --local-dir D:\models\faster-whisper-large-v3

# B. 从旧电脑整目录复制
#    旧机：<environment.json 里的 model 路径>
#    新机：D:\models\faster-whisper-large-v3
```

## 5. 改路径配置

编辑 `skills\koubo-roughcut-pack\scripts\environment.json`，把四项改成新机器的：

```json
{
  "ffmpeg":  "C:\\ffmpeg\\bin\\ffmpeg.exe",
  "ffprobe": "C:\\ffmpeg\\bin\\ffprobe.exe",
  "model":   "D:\\models\\faster-whisper-large-v3",
  "python":  "<插件目录>\\.venv\\Scripts\\python.exe"
}
```

也可以不写文件，改用环境变量：`KOU_BO_FFMPEG`、`KOU_BO_FFPROBE`、`KOU_BO_MODEL`。

## 6. 剪映草稿目录

草稿根目录默认是：

```
C:\Users\<用户>\AppData\Local\JianyingPro\User Data\Projects\com.lveditor.draft\
```

脚本会自动往这里写并注册到草稿列表。**写草稿时先关掉剪映**，装好后打开剪映就能在列表里看到。

## 7. 自检

```powershell
& "<插件目录>\.venv\Scripts\python.exe" "<插件目录>\skills\koubo-roughcut-pack\scripts\roughcut.py" --help
```

能打印参数就说明 ffmpeg/模型路径基本没大问题。第一次粗剪会下载/加载模型，比较慢。

## 8. 用法

在 DSH 对话里：

> 用 `koubo-roughcut-pack` 把这条口播做成剪映草稿，稿子在【口播稿路径】。

流程：粗剪 → 关卡 A 核对 → 三件套包装 → 关卡 B 核对 → 剪映草稿。

## 常见问题

| 现象 | 处理 |
|---|---|
| 找不到 ffmpeg/模型 | 改 `environment.json` 或设 `KOU_BO_*` |
| 写不进输出目录（沙箱） | 把 `--out-dir` 指到 DSH 工作区根目录，跑完再拷回 |
| 剪映列表看不到草稿 | 确认草稿根目录、剪映是否在运行、`root_meta_info.json` 是否注册 |
| 草稿打不开/被加密 | 剪映迁移后会加密，之后不要再用脚本改，重新生成草稿 |
| 英文不是粗斜体 | 剪映首次打开会下载 `Work Sans ExtraBold Italic`，等它下完 |
| 粗剪码率偏低 | 默认两遍 ABR；不要用 `--single-pass` |
