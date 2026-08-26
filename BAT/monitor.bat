@echo off
title MONITORAMENTO
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "& '%~dp0..\scripts\monitor.ps1'"
