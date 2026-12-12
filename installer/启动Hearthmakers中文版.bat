@echo off
title Hearthmakers 简体中文版
set "EXE=%LOCALAPPDATA%\Programs\Hearthmakers-zh-CN\Hearthmakers.exe"
if not exist "%EXE%" (
  echo 没有找到中文版启动副本，请先运行同目录的 install.bat 安装。
  pause
  exit /b 1
)
start "" "%EXE%"
