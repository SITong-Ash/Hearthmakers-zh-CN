# -*- coding: utf-8 -*-
# Hearthmakers 简体中文补丁 - 卸载脚本
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Say($msg) { Write-Host $msg }
function Fail($msg) { Write-Host ""; Write-Host "[失败] $msg" -ForegroundColor Red; exit 1 }

$game = Join-Path $env:APPDATA 'Hearthmakers\game'
$manifestPath = Join-Path $game 'installed.json'
$backupDir = Join-Path $PSScriptRoot 'backup'

Say "=============================================="
Say " Hearthmakers 简体中文补丁 - 卸载"
Say "=============================================="

$running = Get-Process -Name Hearthmakers -ErrorAction SilentlyContinue
if ($running) { Fail "游戏正在运行，请先完全退出 Hearthmakers 再卸载。" }

if (-not (Test-Path $manifestPath)) { Fail "找不到游戏数据：$manifestPath" }
if (-not (Test-Path $backupDir))    { Fail "找不到备份目录，无法还原。请重新安装游戏本体。" }

$latest = Get-ChildItem $backupDir -Filter 'installed.json.*' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $latest) { Fail "备份目录里没有可用的 installed.json 备份。" }

Copy-Item $manifestPath (Join-Path $backupDir 'installed.json.before-uninstall')
Copy-Item -Force $latest.FullName $manifestPath
Say "已还原原始清单 : $($latest.Name)"

$info = Join-Path $backupDir 'install-info.txt'
if (Test-Path $info) {
    $patched = ([regex]::Match((Get-Content $info -Raw), 'patched=([0-9a-f]{64})')).Groups[1].Value
    if ($patched) {
        $blob = Join-Path $game "files\$patched"
        if (Test-Path $blob) { Remove-Item $blob -Force; Say "已删除中文资源 : files\$patched" }
    }
}

try { $null = [System.IO.File]::ReadAllText($manifestPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json }
catch { Fail "还原后的清单无法解析，请手动恢复：$($latest.FullName)" }

Say ""
Say "卸载完成，游戏已恢复英文原版。" -ForegroundColor Green
exit 0
