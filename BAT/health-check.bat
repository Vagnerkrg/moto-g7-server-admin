@echo off
title MOTO G7 - HEALTH CHECK

cd /d "%~dp0.."

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\health-check.ps1"

echo.
echo Health check concluido.
pause
