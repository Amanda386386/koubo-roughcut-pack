# 发布到 npm（这样在 DSH 的「添加插件」里直接填包名就能装）

包名：**`dsh-koubo-roughcut-pack`**（DSH 的插件包名都以 `dsh-` 开头，`dsh-jianying-mcp`、`dshmarket` 都是这个约定）。
发布一次之后，「设置 → 插件 → 添加插件」里填 `dsh-koubo-roughcut-pack` 就能装，以后改版本号再发一次就能更新。

> 前提：npm 上这个名字没被占。发之前可以查一下：
> `https://registry.npmjs.org/dsh-koubo-roughcut-pack` 返回 404 就是可用。

## 1. 一次性登录 npm

这台机器上没装 npm 命令行，只有 DSH 自带的 node + pnpm，所以有两种办法：

**A. 有官方 npm 的终端**（推荐，最省事）

```powershell
npm login          # 输入用户名/密码/邮箱验证码
```

**B. 直接写 token**（在 npmjs.com → Access Tokens 建一个 Automation token）

新建/编辑 `C:\Users\<你的用户名>\.npmrc`：

```
registry=https://registry.npmjs.org/
//registry.npmjs.org/:_authToken=npm_你的token
```

## 2. 发布

```powershell
$node = "C:\Users\Lenovo\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
$pnpm = "C:\Users\Lenovo\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\pnpm\bin\pnpm.mjs"
$env:HTTPS_PROXY = "http://127.0.0.1:30808"   # 直连 GitHub/npm 不通时才需要

cd D:\deepseek\koubo-roughcut-pack-plugin
& $node $pnpm publish --access public --no-git-checks
```

成功后会打印 `+ dsh-koubo-roughcut-pack@1.3.2`。

## 3. 在 DSH 里装

设置 → 插件 → **添加插件** → 填 `dsh-koubo-roughcut-pack` → 安装 → 新开一个会话，技能列表里应该出现「口播粗剪与三件套包装」。

如果之前用本地目录装过旧版（`@local/koubo-roughcut-pack`，链接到 `D:\deepseek\koubo-roughcut-pack-plugin`），装完新版后把旧的那条删掉，避免两个同名技能。

## 4. 以后更新

1. 改代码 → 把 `package.json` 的 `version` 加一（比如 `1.3.3`）
2. 重新执行第 2 步的 publish
3. DSH 插件页里更新（或删掉重装）

> 只更新技能正文（`skills/**/SKILL.md`、`scripts/**`）也必须发新版本号，npm 同一版本号不能覆盖发布。

## 5. 发布前自检

```powershell
cd D:\deepseek\koubo-roughcut-pack-plugin
& $node -e "JSON.parse(require('fs').readFileSync('package.json','utf8')); console.log('package.json OK')"
& $node $pnpm pack --pack-destination .\_pack_check
```

打开生成的 `.tgz` 看一眼，确认里面有 `index.js`、`cordis.patch.yml`、`locale/`、`icon.svg`、`skills/`、`README.md`、`SETUP.md`、`LICENSE`。
`files` 字段没覆盖到的文件不会进包，装到别的机器上就会缺东西。
