# 飞牛 NAS 桌面应用打包 (Pake)

使用 [Pake](https://github.com/tw93/Pake)（基于 Tauri）把飞牛 (FeiNiu) 的 Web 管理页面
打包成一个原生 Windows 桌面 App。仓库内提供了一份可复用的打包脚本
[`scripts/build.ps1`](scripts/build.ps1)，把下面文档中的手动命令封装成了带参数校验的一键脚本。

## 目录结构

```
.
├── scripts/
│   └── build.ps1     # 打包脚本，封装 npx pake-cli 命令
├── icons/
│   └── README.md      # 图标获取与放置说明
└── README.md
```

## 一、环境准备（一次性）

Pake 底层是 Tauri，需要 Node.js + Rust：

```powershell
# 1. Node.js（如果已有跳过，建议 18+）
# 去 nodejs.org 下 LTS 版

# 2. Rust（Pake 编译必需）
# 打开 https://rustup.rs/ 下载 rustup-init.exe，一路默认

# 3. Windows 构建工具（如果没装过 Visual Studio）
# 会自动提示装 Microsoft C++ Build Tools，跟着装即可

# 验证
node -v
cargo -V
```

> 踩坑提示：Rust 首次装完要重开一个终端才认得 `cargo` 命令。

## 二、准备图标

飞牛官方图标可以直接扒：

```powershell
# 浏览器打开你的飞牛管理页面，F12 -> Network -> 过滤 favicon
# 或者直接访问：https://你的飞牛地址/favicon.ico
```

如果拿到的是 PNG，用在线工具（如 icoconvert.com）转成 256x256 的 `.ico`，
命名为 `feiniu.ico`，放到本仓库的 `icons/` 目录下（详见
[`icons/README.md`](icons/README.md)）。

## 三、打包命令

### 方式 A：直接用脚本（推荐）

```powershell
./scripts/build.ps1 -Url "https://xiaoyibao.fnos.net/login"
```

脚本会先检查 Node.js / Rust / 图标文件是否就绪，再拼出等效的
`npx pake-cli` 命令并执行。默认窗口尺寸 1400x900、名称 `FeiNiu`、
图标取 `icons/feiniu.ico`，均可通过参数覆盖，见下方"参数说明"。

### 方式 B：手动命令

```powershell
# 进入你想生成 exe 的目录
cd D:\pake

# 执行打包（首次会很慢，Rust 要编译一堆依赖，10-20 分钟正常）
npx pake-cli https://xiaoyibao.fnos.net/login --name FeiNiu --icon ./feiniu.ico --width 1400 --height 900
```

替换要点：

- 地址已替换为你的飞牛访问域名 `https://xiaoyibao.fnos.net/login`（已经是域名 + 证书方式，不是自签 IP，符合要求）
- `--name` 是最终 exe 的文件名和窗口标题
- 分辨率按你显示器调，飞牛的 Web UI 在 1400x900 下比较舒服

产物在当前目录，形如 `FeiNiu_1.0.0_x64_en-US.msi`，安装完开始菜单和桌面都有图标。

## 四、参数说明

| 脚本参数 | 对应 pake-cli 参数 | 说明 |
| --- | --- | --- |
| `-Url` | 位置参数 | 飞牛访问地址（必填） |
| `-Name` | `--name` | exe 文件名 / 窗口标题，默认 `FeiNiu` |
| `-Icon` | `--icon` | 图标路径，默认 `icons/feiniu.ico` |
| `-Width` / `-Height` | `--width` / `--height` | 窗口尺寸，默认 1400x900 |
| `-HideTitleBar` | `--hide-title-bar` | 隐藏标题栏，更像原生 App |
| `-Fullscreen` | `--fullscreen` | 启动即全屏 |
| `-AlwaysOnTop` | `--always-on-top` | 窗口置顶 |
| `-DisableWebShortcuts` | `--disabled-web-shortcuts` | 禁用 Ctrl+R 刷新等浏览器快捷键，防止误触 |
| `-UserAgent` | `--user-agent` | 自定义 UA |
| `-CnMirror` | - | 打包前把 npm registry 切到淘宝镜像，解决 `npx` 拉包慢的问题 |

示例：

```powershell
./scripts/build.ps1 -Url "https://xiaoyibao.fnos.net/login" -HideTitleBar -Fullscreen -CnMirror
```

## 五、必须提前想到的几个坑

1. **自签证书会直接白屏或报错。** Pake 基于系统 WebView2，对证书检查比 Chrome
   严格得多。如果你飞牛是 `https://192.168.x.x` + 自签，打包出来的 App 大概率打不开。
   解决方案：走域名子域名 + 正式证书（Let's Encrypt 或你现有的方案），或者临时用
   `http://内网IP` 也行但会有安全警告。
2. **首次登录后 Cookie 会持久化。** Pake 有独立的 WebView2 数据目录，登录一次之后
   不用反复登。数据存在 `%LOCALAPPDATA%\com.pake.<Name>\`，需要清空登录状态就删这个文件夹。
3. **文件下载路径。** 默认下载到系统"下载"文件夹，飞牛下载大文件时会正常触发浏览器的
   下载行为，没问题。
4. **上传大文件。** WebView2 对大文件上传偶尔会卡进度条，如果经常传几十 GB 的东西，
   还是用 SMB 挂盘更稳；Pake App 更适合日常管理、看仪表盘、装 App、改配置这类操作。
5. **npx 网络问题。** `npx pake-cli` 第一次会去 npm 拉包，如果国内网络慢，可以先换源
   （脚本可用 `-CnMirror` 参数自动处理）：

   ```powershell
   npm config set registry https://registry.npmmirror.com
   ```

6. **更新维护。** 飞牛 Web UI 升级不影响 App（因为 App 只是个壳，加载的还是实时页面）。
   但如果 Pake 本身升级、或你想改窗口尺寸、图标，需要重新打包一次。

## 建议的执行顺序

1. 先装 Rust（这步最耗时且最容易卡）
2. 确认飞牛能通过正式域名正常访问且证书有效 —— 先在浏览器里验证，别到打包完了才发现证书问题
3. 扒图标，放到 `icons/feiniu.ico`
4. 运行 `./scripts/build.ps1 -Url "..."`，去泡杯茶等 15 分钟
5. 装完试用，不满意就调参数重打
