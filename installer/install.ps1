# -*- coding: utf-8 -*-
# Hearthmakers 简体中文补丁 - 安装脚本 (PowerShell 5.1+)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ---- 补丁针对的游戏版本指纹（原始 bundle 的 sha256 / 大小）----
$OriginHash = 'a7e961a42fa029b4b617535e2484e807e1563fa5a6cd01ec1c05da3abd095a67'
$OriginSize = 2254262
$Rel        = 'assets/index-CY7Tnx7_.js'

function Say($msg) { Write-Host $msg }
function Fail($msg) { Write-Host ""; Write-Host "[失败] $msg" -ForegroundColor Red; exit 1 }

$game   = Join-Path $env:APPDATA 'Hearthmakers\game'
$manifestPath = Join-Path $game 'installed.json'
$patchJs = Join-Path $PSScriptRoot 'patch\index-CY7Tnx7_.js'
$backupDir = Join-Path $PSScriptRoot 'backup'

Say "=============================================="
Say " Hearthmakers 简体中文补丁 - 安装"
Say "=============================================="

if (-not (Test-Path $patchJs))     { Fail "找不到补丁文件：$patchJs" }
if (-not (Test-Path $manifestPath)){ Fail "找不到游戏数据：$manifestPath`n请先正常启动一次游戏，让它下载游戏本体。" }

$running = Get-Process -Name Hearthmakers -ErrorAction SilentlyContinue
if ($running) { Fail "游戏正在运行，请先完全退出 Hearthmakers（包括托盘图标）后再安装。" }

$patchBytes = [System.IO.File]::ReadAllBytes($patchJs)
$sha = [System.Security.Cryptography.SHA256]::Create()
$newHash = -join ($sha.ComputeHash($patchBytes) | ForEach-Object { $_.ToString('x2') })
$newSize = $patchBytes.Length
Say "补丁文件 : $([math]::Round($newSize/1MB,2)) MB  sha256=$($newHash.Substring(0,16))…"

$raw = [System.IO.File]::ReadAllText($manifestPath, [System.Text.Encoding]::UTF8)
$pattern = '("' + [regex]::Escape($Rel) + '"\s*:\s*)\{[^}]*\}'
$m = [regex]::Matches($raw, $pattern)
if ($m.Count -ne 1) { Fail "installed.json 里没有找到唯一的游戏主程序条目，可能游戏版本不兼容。" }
$oldEntryJson = $m[0].Value
$currentHash = ([regex]::Match($oldEntryJson, '"hash"\s*:\s*"([0-9a-f]{64})"')).Groups[1].Value
$currentSize = ([regex]::Match($oldEntryJson, '"size"\s*:\s*(\d+)')).Groups[1].Value

if ($currentHash -eq $newHash) {
    Say "当前已经是汉化状态，无需重复安装。"
    exit 0
}
# 允许在旧版汉化之上重新安装（旧补丁哈希记录在 backup\install-info.txt）
$prevPatched = ''
$infoFile = Join-Path $backupDir 'install-info.txt'
if (Test-Path $infoFile) {
    $line = Select-String -Path $infoFile -Pattern '^patched=([0-9a-f]{64})' | Select-Object -First 1
    if ($line) { $prevPatched = $line.Matches[0].Groups[1].Value }
}
if ($prevPatched -ne '' -and $currentHash -eq $prevPatched) {
    $already = $true
    Say '检测到已安装过旧版本汉化，将覆盖更新。'
} elseif ($currentHash -ne $OriginHash -or $currentSize -ne "$OriginSize") {
    Say ""
    Say "当前游戏主程序与补丁适配的版本不一致："
    Say "  期望: $OriginHash ($OriginSize 字节)"
    Say "  实际: $currentHash ($currentSize 字节)"
    Fail "游戏已更新或文件被改动，补丁需要重新适配。为避免白屏，本次安装已中止（未修改任何文件）。"
}

# ---- 备份（仅在从官方原版转为汉化时备份一次；覆盖更新不重复备份）----
if (-not (Test-Path $backupDir)) { New-Item -ItemType Directory $backupDir | Out-Null }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupFile = ''
if (-not $already) {
    $backupFile = Join-Path $backupDir "installed.json.$stamp"
    Copy-Item $manifestPath $backupFile
}
if ($backupFile) { Say "已备份原始清单 : $backupFile" }

# ---- 写入补丁 blob（内容寻址文件名 = sha256）----
$blobPath = Join-Path $game "files\$newHash"
[System.IO.File]::WriteAllBytes($blobPath, $patchBytes)
Say "已写入中文资源 : files\$newHash"

# ---- 只替换清单中的主程序条目，其余字节不变 ----
$newEntryJson = '{"hash":"' + $newHash + '","size":' + $newSize + '}'
$newRaw = $raw.Substring(0, $m[0].Index) + $m[0].Groups[1].Value + $newEntryJson + $raw.Substring($m[0].Index + $oldEntryJson.Length)

# ---- 先验证 JSON 可解析，再落盘 ----
$tmp = "$manifestPath.patchtmp"
[System.IO.File]::WriteAllText($tmp, $newRaw, (New-Object System.Text.UTF8Encoding($false)))
try {
    $null = [System.IO.File]::ReadAllText($tmp, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
} catch {
    Remove-Item $tmp -Force
    Fail "生成的清单无法被解析，已放弃写入：$($_.Exception.Message)"
}
Move-Item -Force $tmp $manifestPath

# ---- 安装后校验 ----
$check = [System.IO.File]::ReadAllText($manifestPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
$entry = $check.files.'assets/index-CY7Tnx7_.js'
if ($entry.hash -ne $newHash -or [int]$entry.size -ne $newSize) { Fail "写入后校验失败，请运行 uninstall 恢复。" }
$blobCheck = -join ($sha.ComputeHash([System.IO.File]::ReadAllBytes($blobPath)) | ForEach-Object { $_.ToString('x2') })
if ($blobCheck -ne $newHash) { Fail "写入的 blob 校验失败，请运行 uninstall 恢复。" }

"patched=$newHash`nprevious=$OriginHash`ntime=$stamp" | Set-Content -Path (Join-Path $backupDir 'install-info.txt') -Encoding UTF8


# ---- 让中文成为默认语言：备份并重置界面设置 ----
$lsDir = Join-Path $env:APPDATA 'Hearthmakers\Local Storage\leveldb'
if (Test-Path $lsDir) {
    $lsBackup = Join-Path $backupDir "leveldb.$stamp"
    Copy-Item $lsDir $lsBackup -Recurse -Force
    Remove-Item $lsDir -Recurse -Force
    Say "已重置界面设置以启用中文（原设置备份在 backup\leveldb.$stamp）"
}

# ---- 启动副本：原安装目录若被系统打上低完整性标签会导致游戏起不来 ----
$installDir = Join-Path $env:LOCALAPPDATA 'Programs\hearthmakers-desktop'
$copyDir    = Join-Path $env:LOCALAPPDATA 'Programs\Hearthmakers-zh-CN'
$copyExe    = Join-Path $copyDir 'Hearthmakers.exe'
if ((Test-Path (Join-Path $installDir 'Hearthmakers.exe')) -and (-not (Test-Path $copyExe))) {
    Say "正在创建中文版启动副本（约 350 MB，只需一次）..."
    cmd /c "xcopy `"$installDir`" `"$copyDir`" /E /I /H /Y >nul"
}
if (Test-Path $copyExe) {
    $ws  = New-Object -ComObject WScript.Shell
    $lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Hearthmakers 中文版.lnk'
    $sc = $ws.CreateShortcut($lnk)
    $sc.TargetPath       = $copyExe
    $sc.WorkingDirectory = $copyDir
    $sc.IconLocation     = $copyExe + ',0'
    $sc.Description      = 'Hearthmakers 简体中文版'
    $sc.Save()
    Say "已创建桌面快捷方式：Hearthmakers 中文版"
}

Say ""
Say "安装完成！" -ForegroundColor Green
Say "启动方式：双击桌面「Hearthmakers 中文版」快捷方式（或 install.bat 同目录的 启动Hearthmakers中文版.bat）"
Say "如需还原，双击 uninstall.bat。"
exit 0
