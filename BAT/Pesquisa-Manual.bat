@echo off

title PESQUISA MANUAL

set "MotoHost=<MOTO_TAILSCALE_IP>"
set "MotoUser=<MOTO_USER>"
set "MotoPort=<SSH_PORT>"
set "SshKey=%USERPROFILE%\.ssh\moto_g7_auto"

powershell.exe -NoProfile -WindowStyle Hidden -Command ^
    "$sshArgs = @(" ^
        "'-f'," ^
        "'-n'," ^
        "'-i'," ^
        "'%SshKey%'," ^
        "'-o'," ^
        "'IdentitiesOnly=yes'," ^
        "'-o'," ^
        "'BatchMode=yes'," ^
        "'-o'," ^
        "'RequestTTY=no'," ^
        "'-o'," ^
        "'ConnectTimeout=3'," ^
        "'-p'," ^
        "'%MotoPort%'," ^
        "'%MotoUser%@%MotoHost%'," ^
        "'cd ~/video_automation/pesquisa && nohup python ciclo_diario.py --manual </dev/null > ~/video_automation/logs/video_automation_manual.log 2>&1 & exit'" ^
    "); Start-Process -FilePath 'ssh.exe' -ArgumentList $sshArgs -WindowStyle Hidden"

exit /b 0
