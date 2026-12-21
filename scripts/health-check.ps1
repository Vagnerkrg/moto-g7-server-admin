$MotoHost = "<MOTO_TAILSCALE_IP>"
$SshPort = <SSH_PORT>
$ApiPort = 8080

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "       MOTO G7 - HEALTH CHECK" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1] Tailscale / conectividade" -ForegroundColor Yellow
$Ping = Test-Connection -ComputerName $MotoHost -Count 2 -Quiet

if ($Ping) {
    Write-Host "OK - Moto G7 acessivel" -ForegroundColor Green
} else {
    Write-Host "ERRO - Moto G7 inacessivel" -ForegroundColor Red
}

Write-Host ""
Write-Host "[2] SSH - porta $SshPort" -ForegroundColor Yellow
$Ssh = Test-NetConnection $MotoHost -Port $SshPort -InformationLevel Quiet

if ($Ssh) {
    Write-Host "OK - SSH disponivel" -ForegroundColor Green
} else {
    Write-Host "ERRO - SSH indisponivel" -ForegroundColor Red
}

Write-Host ""
Write-Host "[3] FastAPI - porta $ApiPort" -ForegroundColor Yellow
$Api = Test-NetConnection $MotoHost -Port $ApiPort -InformationLevel Quiet

if ($Api) {
    Write-Host "OK - FastAPI disponivel" -ForegroundColor Green
} else {
    Write-Host "ERRO - FastAPI indisponivel" -ForegroundColor Red
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "             TESTE CONCLUIDO" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
