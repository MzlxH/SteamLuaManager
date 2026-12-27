# SteamLuaManager

自研管理端（路线 B）+ 复用 OpenSteamTool 内核的 Steam 入库 / Lua 清单管理桌面软件。
原生桌面窗口（WebView2），霓虹玻璃界面，每个游戏使用 Steam 官方 CDN 的真实素材（library_hero 背景、library_600x900 海报、透明 logo）。

## 下载

- **免安装版**：前往 [Releases](../../releases/latest) 下载 `SteamLuaManager.exe`（PyInstaller 单文件，无需安装 Python）。
- **源码运行**：克隆本仓库后双击 `start.bat`，或 `python run.py`（需要 Python 3.10+）。

## 启动

- **可执行文件**：双击 `SteamLuaManager.exe`（单文件，无需安装 Python）。
- **桌面快捷方式**：双击桌面上的 `SteamLuaManager` 图标（安装脚本或 exe 创建）。
- **后台运行**：设置页「后台运行」开关（默认开）——开启后点窗口的 × 会隐藏到系统托盘，入库、桥接与清单监听继续在后台运行；双击托盘图标或再次双击桌面快捷方式可重新显示，托盘菜单里可以退出。关闭后点 × 直接退出。
- **源码方式**：双击 `start.bat`，或 `python run.py`（需要 Python 3.10+，仅用标准库；桌面窗口需要 `pip install pywebview`，没有时会退回 Edge 独立窗口）。

命令行参数（源码方式）：`--port 27360` 指定端口，`--browser` 用默认浏览器标签页打开，`--no-browser` 只起服务，`--app-window` 用 Edge 独立窗口代替原生窗口。
数据目录默认在 exe 同级的 `data/`，可用环境变量 `STEAMLUA_DATA` 覆盖。

## 如何入库到 Steam

1. 在顶部搜索框输入游戏名或 AppID，回车搜索。
2. 在搜索结果卡片上点 **「入库到 Steam」**（或点开游戏详情，在抽屉底部点同名按钮）。
3. 弹窗会依次显示：写入 Lua 清单 → 下载 manifest → 检查 OpenSteamTool 内核 → 重启 Steam 生效。
4. 完全退出 Steam 后重新打开，游戏就会出现在 Steam 库里。

如果弹窗提示内核未安装 / 未启用，点「打开内核面板」安装或启用一次即可（首页顶部横幅也会提示）。
入库前请确认「内核」面板里内核是运行状态，且 `opensteamtool.toml` 已就绪。

## 功能

- **Steam 路径**：自动探测（注册表 / 常见目录），也可在「设置」里手动指定；只读取 `config/lua` 与内核文件，不会主动改动 Steam 目录，除非点击对应按钮。
- **搜索与入库**：按游戏名或 AppID 搜索 Steam 商店；详情页展示简介、类型、发行日期、DLC 列表、depot 数量。
- **一键入库**：写入 Lua（真实密钥 + `setManifestid`）、下载 manifest 到 `depotcache`、检查/启用内核，并给出逐步结果。
- **Lua 管理**：预览、仅写入 Lua、启用/禁用（移动到 `Disable` 子目录）、固定版本、删除。
- **密钥库**：一键刷新（约 24 万条密钥 / 9 千 token），本地缓存于 `data/cache/v1`。
- **Manifest 下载**：从取码上游（ManifestHub / ManifestDeX / wudrm 等，可测试可用性）获取 manifest，写入 Steam 的 `depotcache` 目录；支持清单监听与 ManifestHub Key（DPAPI 加密保存）。
- **OpenSteamTool 内核**：检测已安装版本与最新版本，一键安装 / 更新 / 启用 / 禁用 / 卸载；拉取按本机 `steamclient.dll` / `steamui.dll` SHA256 签名的 `opensteamtool.toml`；写入只读 `steam.cfg` 禁止 Steam 自动更新。
- **桥接服务**：`127.0.0.1:27361` 的 `POST /api/import`，可接收外部（如浏览器脚本）发来的商店链接/AppID 直接入库。
- **修改器**：侧栏「修改器」页内置 Game Cheats Manager（dyang886/Game-Cheats-Manager）的修改器数据库（`trainers_db/gcm_trainers.json`，1106 条：GCM 专属 / 社区上传 / CE 脚本），并在线搜索风灵月影（FLiNG Trainer）；支持中文游戏名（先经 Steam 商店匹配英文名再搜索），可查看功能列表、下载修改器到 `data/trainers` 或打开网页。
- **随机推荐**：首页「随机推荐」从 Steam 热门/新品/特惠里随机挑 10 个未入库游戏，点「换一批」重新随机，点卡片看详情或直接入库。
- **最近入库**：首页「最近入库」按写入时间显示最近 10 个已入库游戏，可进「已入库」页查看全部。
- **外观**：深色霓虹玻璃主题，首页大图随选中游戏切换背景。

## 目录结构

```
SteamLuaManager/
├─ SteamLuaManager.exe 桌面软件（PyInstaller 单文件，内嵌前端与后端；发布在 Releases）
├─ SteamLuaManager.spec PyInstaller 打包配置
├─ app.ico             应用图标
├─ run.py              源码入口（HTTP 服务 + 原生窗口）
├─ start.bat           Windows 启动脚本（优先启动 exe）
├─ app/                后端（纯标准库）
│  ├─ config.py        数据目录、设置、DPAPI 加密、活动记录
│  ├─ http_util.py     带重试的 HTTP 客户端
│  ├─ steam.py         Steam 路径探测、lua 目录、depotcache
│  ├─ steamcmd.py      api.steamcmd.net / 商店 appdetails 与缓存
│  ├─ keys.py          密钥库下载与解析
│  ├─ lua.py           lua 解析 / 生成 / 启用禁用 / 固定版本
│  ├─ manifest.py      取码上游、manifest 下载、清单监听
│  ├─ kernel.py        OpenSteamTool 内核安装/更新/启停/卸载、toml、steam.cfg
│  ├─ covers.py        游戏素材下载与缓存
│  ├─ bridge.py        桥接服务（27361）
│  └─ server.py        HTTP API 与静态页面
├─ ui/                 前端（React 19 + esbuild）
│  ├─ src/main.jsx     界面逻辑
│  ├─ src/styles.css   霓虹玻璃样式
│  ├─ index.html       页面（内联样式与 dist/app.js）
│  └─ dist/app.js      构建产物
├─ trainers_db/        修改器数据库（GCM / FLiNG / CE 脚本索引）
└─ data/               运行时数据（自动创建，不纳入版本库）
   ├─ settings.json    设置（steamPath、主题、ManifestHub Key 密文等）
   ├─ cache/v1         密钥库缓存
   ├─ cache/appinfo    游戏 depot 信息缓存
   ├─ cache/store      商店详情缓存
   ├─ covers/          游戏素材缓存
   ├─ library.json     最近入库记录
   └─ activity.json    操作记录
```

## 重新构建

前端（修改 `ui/src/main.jsx` 后）：

```bash
cd ui
esbuild src/main.jsx --bundle --format=iife --minify --loader:.jsx=jsx --outfile=dist/app.js
```

修改 `ui/src/styles.css` 后需把样式重新内联进 `ui/index.html` 的 `<style>` 块。

桌面 exe（修改后端或前端后）：

```bash
pip install pywebview pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name SteamLuaManager --icon app.ico --add-data "ui;ui" --collect-all webview --hidden-import webview.platforms.edgechromium run.py
copy dist\SteamLuaManager.exe .
```

## 实测记录（开发环境）

- 桌面 exe：原生窗口（WebView2）正常渲染，标题 `SteamLuaManager`，真实 Steam 库 11 个游戏全部显示。
- 一键入库（沙箱）：2223980 写入 Lua + 下载 1 个 depot 的 manifest（161,923 字节）+ 内核状态提示 + 重启提示，端到端 UI 测试 12 项全过、零 console error。
- 密钥库刷新：243,435 条密钥 / 9,100 token。
- Manifest 下载：2358721 的 5,004,341 字节 manifest 写入沙箱 `depotcache`。
- 上游测试：ManifestDeX、wudrm 可用；steamrun、OpenSteamTool 上游不可用。
- 内核：1.5.9 安装 / 禁用 / 启用 / 卸载通过（文件 `dwmapi.dll` + `OpenSteamTool.dll`）。
- 桥接导入：`POST /api/import` 导入 1091500 成功。

## 合规与许可

- 内核部分来自 [OpenSteamTool](https://github.com/OpenSteamTool/OpenSteamTool)（GPL-3.0），本工具仅负责下载、释放与启停，不修改其二进制。
- 本项目仅供个人学习与已拥有内容的离线管理使用；请遵守 Steam 服务条款与当地法律，不要用于盗版或商业分发。
