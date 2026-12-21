@echo off
setlocal EnableExtensions

title CONTROL ON/OFF PIPELINE

set "CONTROL=%~dp0..\scripts\pipeline-control.ps1"

set "MOTO_HOST=<MOTO_TAILSCALE_IP>"
set "MOTO_USER=<MOTO_USER>"
set "MOTO_PORT=<SSH_PORT>"
set "SSH_KEY=%USERPROFILE%\.ssh\moto_g7_auto"

:MENU
cls

echo ==========================================
echo        VIDEO AUTOMATION - CONTROL
echo ==========================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%CONTROL%" STATUS

echo.
echo ==========================================
echo [1] LIGAR PIPELINE
echo [2] DESLIGAR PIPELINE
echo [3] RESETAR MONITOR
echo [4] SAIR
echo ==========================================
echo.

choice /C 1234 /N /M "Escolha: "

if errorlevel 4 goto END
if errorlevel 3 goto RESET
if errorlevel 2 goto OFF
if errorlevel 1 goto ON
goto MENU

:ON
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%CONTROL%" ON
goto MENU

:OFF
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%CONTROL%" OFF
goto MENU

:RESET
cls

echo ==========================================
echo        VIDEO AUTOMATION - FULL RESET
echo ==========================================
echo.
echo ATENCAO: este comando apagara a execucao atual,
echo o historico do monitor e o historico da pesquisa.
echo A Suite sera deixada pronta para uma nova sessao.
echo.

ssh -p %MOTO_PORT% -i "%SSH_KEY%" ^
    %MOTO_USER%@%MOTO_HOST% ^
    "python ~/video_automation/bin/pipeline_reset.py full"

echo.
echo ==========================================
echo FULL RESET concluido.
echo Monitor e pesquisa zerados.
echo ==========================================
echo.

pause
goto MENU

:END
endlocal
exit /b 0
