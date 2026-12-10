$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$python = Join-Path `
    $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Virtual Environment tapilmadi."
}

$engine = Join-Path `
    $env:LOCALAPPDATA "ReelDrop\engine\yt-dlp.exe"

if (-not (Test-Path $engine)) {
    throw "yt-dlp engine tapilmadi."
}

$ffmpeg = (
    Get-Command ffmpeg -CommandType Application |
    Select-Object -First 1
).Source

$ffprobe = (
    Get-Command ffprobe -CommandType Application |
    Select-Object -First 1
).Source

Write-Host "Running automated tests..."

& $python -m pytest -q

if ($LASTEXITCODE -ne 0) {
    throw "Tests failed. Build cancelled."
}

Write-Host "Creating Windows icon..."

@'
import struct
from pathlib import Path

from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt, QBuffer, QIODevice

app = QGuiApplication([])

renderer = QSvgRenderer("assets/logo/reeldrop.svg")

if not renderer.isValid():
    raise RuntimeError("Invalid SVG")

image = QImage(
    256,
    256,
    QImage.Format.Format_ARGB32
)

image.fill(Qt.GlobalColor.transparent)

painter = QPainter(image)
renderer.render(painter)
painter.end()

buffer = QBuffer()
buffer.open(QIODevice.OpenModeFlag.WriteOnly)

if not image.save(buffer, "PNG"):
    raise RuntimeError("PNG conversion failed")

png = bytes(buffer.data())

header = struct.pack("<HHH", 0, 1, 1)

entry = struct.pack(
    "<BBBBHHII",
    0, 0, 0, 0,
    1, 32,
    len(png),
    22
)

Path("assets/logo/reeldrop.ico").write_bytes(
    header + entry + png
)
'@ | & $python -

if ($LASTEXITCODE -ne 0) {
    throw "Icon creation failed."
}

Write-Host "Building ReelDrop.exe..."

$arguments = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onedir",
    "--windowed",
    "--name", "ReelDrop",
    "--icon", "assets/logo/reeldrop.ico",
    "--add-data", "assets;assets",
    "--add-data", "$engine;engine",
    "--add-data", "$ffmpeg;tools",
    "--add-data", "$ffprobe;tools",
    "--collect-all", "instaloader",
    "main.py"
)

& $python @arguments

if ($LASTEXITCODE -ne 0) {
    throw "Build failed."
}

Write-Host ""
Write-Host "ReelDrop build completed."
Write-Host "dist\ReelDrop\ReelDrop.exe"