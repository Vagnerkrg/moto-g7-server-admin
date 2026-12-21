$MotoHost = "<MOTO_TAILSCALE_IP>"
$MotoUser = "<MOTO_USER>"
$MotoPort = <SSH_PORT>
$SshKey = "$env:USERPROFILE\.ssh\moto_g7_auto"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "          MOTO G7 - ADMIN" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Host: $MotoHost" -ForegroundColor Yellow
Write-Host "SSH Port: $MotoPort" -ForegroundColor Yellow
Write-Host "Authentication: SSH Key" -ForegroundColor Yellow
Write-Host ""

Write-Host "Connecting to Moto G7..." -ForegroundColor Green
Write-Host ""

$Target = $MotoUser + "@" + $MotoHost

ssh -i $SshKey -o IdentitiesOnly=yes -p $MotoPort $Target
