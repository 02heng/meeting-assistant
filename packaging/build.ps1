$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$env:PIP_CACHE_DIR = "D:\pip-cache"
$env:HF_HOME = "D:\meeting-assistant\hf"
$env:XDG_CACHE_HOME = "D:\meeting-assistant\cache"

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "未找到虚拟环境，请先运行: python -m venv .venv"
}

& $python -m pip install --cache-dir D:\pip-cache pyinstaller
$dist = "D:\meeting-assistant\dist"
$work = "D:\meeting-assistant\pyinstaller-work"
New-Item -ItemType Directory -Force -Path $dist, $work | Out-Null

& $python -m PyInstaller --noconfirm --clean `
    --distpath $dist `
    --workpath $work `
    (Join-Path $root "packaging\meeting_assistant.spec")
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller 打包失败，退出码 $LASTEXITCODE"
}

Write-Host "可执行文件目录: $dist\MeetingAssistant"
Write-Host "源码未打入数据包。Whisper 模型运行时下载到 D:\meeting-assistant\models"
