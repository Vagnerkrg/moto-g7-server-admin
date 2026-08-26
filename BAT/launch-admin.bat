@echo off
title MOTO G7 - ADMIN

cd /d "%~dp0.."

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\admin.ps1"

pause
