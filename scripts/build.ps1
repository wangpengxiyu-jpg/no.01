<#
.SYNOPSIS
    使用 Pake 将飞牛 NAS Web 管理页面打包为 Windows 桌面应用。

.DESCRIPTION
    对 `npx pake-cli` 的封装，提供前置环境检查（Node.js / Rust / 图标文件
    是否就绪），并支持通过参数自定义地址、名称、图标、窗口尺寸及常见开关，
    避免每次手敲一长串命令。

.PARAMETER Url
    飞牛管理页面地址，建议使用带正式证书的域名，例如 https://xiaoyibao.fnos.net/login。
    若使用自签证书的 IP 地址，打包出的 App 大概率白屏，请先在浏览器中确认可
    正常访问。

.PARAMETER Name
    生成的 exe 文件名 / 窗口标题，默认 FeiNiu。

.PARAMETER Icon
    图标文件路径（.ico，建议 256x256），默认是脚本上级目录下的
    icons/feiniu.ico。

.PARAMETER Width
    窗口宽度，默认 1400。

.PARAMETER Height
    窗口高度，默认 900。

.PARAMETER HideTitleBar
    隐藏标题栏，更像原生 App。

.PARAMETER Fullscreen
    启动即全屏。

.PARAMETER AlwaysOnTop
    窗口置顶。

.PARAMETER DisableWebShortcuts
    禁用 Ctrl+R 刷新等浏览器快捷键，防止误触。

.PARAMETER UserAgent
    自定义 UA。

.PARAMETER CnMirror
    打包前把 npm registry 切到淘宝镜像，解决 npx 拉包慢的问题。

.EXAMPLE
    ./scripts/build.ps1 -Url "https://xiaoyibao.fnos.net/login"

.EXAMPLE
    ./scripts/build.ps1 -Url "https://xiaoyibao.fnos.net/login" -HideTitleBar -Fullscreen -CnMirror
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Url,

    [string]$Name = "FeiNiu",

    [string]$Icon = (Join-Path $PSScriptRoot "..\icons\feiniu.ico"),

    [int]$Width = 1400,

    [int]$Height = 900,

    [switch]$HideTitleBar,

    [switch]$Fullscreen,

    [switch]$AlwaysOnTop,

    [switch]$DisableWebShortcuts,

    [string]$UserAgent,

    [switch]$CnMirror
)

$ErrorActionPreference = "Stop"

function Test-Command($cmd) {
    return [bool](Get-Command $cmd -ErrorAction SilentlyContinue)
}

Write-Host "== 环境检查 ==" -ForegroundColor Cyan

if (-not (Test-Command "node")) {
    Write-Error "未检测到 Node.js，请先从 https://nodejs.org 安装 LTS 版本（建议 18+）。"
}
node -v

if (-not (Test-Command "cargo")) {
    Write-Error "未检测到 Rust/cargo，请先从 https://rustup.rs 安装。首次安装完需要重新打开一个终端才能识别 cargo 命令。"
}
cargo -V

if (-not (Test-Path $Icon)) {
    Write-Warning "图标文件不存在: $Icon"
    Write-Warning "请先准备一个 256x256 的 .ico 文件放到该路径，或通过 -Icon 指定其他路径。"
    Write-Warning "获取方式：浏览器打开飞牛管理页面 -> F12 -> Network -> 过滤 favicon，或直接访问 <飞牛地址>/favicon.ico"
    exit 1
}

if ($CnMirror) {
    Write-Host "`n== 切换 npm 源为淘宝镜像 ==" -ForegroundColor Cyan
    npm config set registry https://registry.npmmirror.com
}

Write-Host "`n== 打包参数 ==" -ForegroundColor Cyan
Write-Host "URL:    $Url"
Write-Host "Name:   $Name"
Write-Host "Icon:   $Icon"
Write-Host "Size:   ${Width}x${Height}"

$pakeArgs = @($Url, "--name", $Name, "--icon", $Icon, "--width", $Width, "--height", $Height)

if ($HideTitleBar)          { $pakeArgs += "--hide-title-bar" }
if ($Fullscreen)            { $pakeArgs += "--fullscreen" }
if ($AlwaysOnTop)           { $pakeArgs += "--always-on-top" }
if ($DisableWebShortcuts)   { $pakeArgs += "--disabled-web-shortcuts" }
if ($UserAgent)             { $pakeArgs += @("--user-agent", $UserAgent) }

Write-Host "`n== 开始打包（首次运行 Rust 依赖编译较慢，10-20 分钟属正常）==" -ForegroundColor Cyan
npx pake-cli @pakeArgs

Write-Host "`n== 完成 ==" -ForegroundColor Green
Write-Host "产物在当前目录，形如 ${Name}_x.x.x_x64_en-US.msi"
Write-Host "安装完成后开始菜单和桌面会出现对应图标。"
