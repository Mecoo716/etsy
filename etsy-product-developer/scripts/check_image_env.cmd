@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0check_image_env.ps1" %*
