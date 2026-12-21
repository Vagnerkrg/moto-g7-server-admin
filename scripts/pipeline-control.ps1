param(
    [ValidateSet("ON","OFF","STATUS")]
    [string]$Action = "STATUS"
)

$ErrorActionPreference = "Stop"

# =====================================================================
# VIDEO AUTOMATION - PIPELINE CONTROL
# =====================================================================

$AdminRoot = Split-Path -Parent $PSScriptRoot
$AutomationRoot = Join-Path $AdminRoot "VIDEO_AUTOMATION"

$ControlDir = Join-Path $AdminRoot "DADOS\CONTROL"
$StateFile = Join-Path $ControlDir "pipeline-control.json"
$LogDir = Join-Path $ControlDir "logs"

New-Item -ItemType Directory -Path $ControlDir -Force | Out-Null
New-Item -ItemType Directory -Path $LogDir -Force | Out-Null

# =====================================================================
# OLLAMA
# =====================================================================

$OllamaExe = "ollama.exe"
$OllamaPort = 11434

$OllamaLog = Join-Path $LogDir "ollama.log"
$OllamaErrorLog = Join-Path $LogDir "ollama-error.log"

# =====================================================================
# MONEYPRINTER
# =====================================================================

$MptRoot = "C:\Projetos\MoneyPrinterTurbo-main"
$MptPython = Join-Path $MptRoot ".venv\Scripts\python.exe"
$MptMain = Join-Path $MptRoot "main.py"
$MptPort = 8080

$MptLog = Join-Path $LogDir "moneyprinter.log"
$MptErrorLog = Join-Path $LogDir "moneyprinter-error.log"

# =====================================================================
# WATCHER
# =====================================================================

$WatcherScriptPath = Join-Path `
    $AutomationRoot `
    "CODIGOS\WATCHER\publish_watcher.py"

$WatcherPort = 8081

$WatcherLog = Join-Path $LogDir "watcher.log"
$WatcherErrorLog = Join-Path $LogDir "watcher-error.log"

# =====================================================================
# MOTO G7 / SCHEDULER
# =====================================================================

$MotoHost = "<MOTO_TAILSCALE_IP>"
$MotoUser = "<MOTO_USER>"
$MotoPort = <SSH_PORT>
$SshKey = "$env:USERPROFILE\.ssh\moto_g7_auto"

$SchedulerScript = "~/video_automation/pesquisa/ciclo_diario.py"
$SchedulerPidFile = "~/.video_automation_scheduler.pid"

# =====================================================================
# ESTADO
# =====================================================================

function Read-ControlState {

    if (-not (Test-Path $StateFile)) {
        return [pscustomobject]@{
            pipeline = "OFF"
            ollama_pid = $null
            mpt_pid = $null
            watcher_pid = $null
            scheduler_pid = $null

            ollama_owned = $false
            mpt_owned = $false
            watcher_owned = $false
            scheduler_owned = $false

            updated_at = $null
        }
    }

    try {
        return Get-Content `
            $StateFile `
            -Raw `
            -Encoding UTF8 |
            ConvertFrom-Json
    }
    catch {
        return [pscustomobject]@{
            pipeline = "OFF"
            ollama_pid = $null
            mpt_pid = $null
            watcher_pid = $null
            scheduler_pid = $null

            ollama_owned = $false
            mpt_owned = $false
            watcher_owned = $false
            scheduler_owned = $false

            updated_at = $null
        }
    }
}

function Write-ControlState {

    param(
        [string]$Pipeline,
        $OllamaPid,
        $MptPid,
        $WatcherPid,
        $SchedulerPid,
        [bool]$OllamaOwned,
        [bool]$MptOwned,
        [bool]$WatcherOwned,
        [bool]$SchedulerOwned
    )

    $state = [ordered]@{
        pipeline = $Pipeline

        ollama_pid = $OllamaPid
        mpt_pid = $MptPid
        watcher_pid = $WatcherPid
        scheduler_pid = $SchedulerPid

        ollama_owned = $OllamaOwned
        mpt_owned = $MptOwned
        watcher_owned = $WatcherOwned
        scheduler_owned = $SchedulerOwned

        updated_at = (Get-Date).ToString("o")
    }

    $state |
        ConvertTo-Json |
        Set-Content `
            $StateFile `
            -Encoding UTF8
}

# =====================================================================
# WINDOWS
# =====================================================================

function Test-LocalProcess {

    param($ProcessIdValue)

    if (-not $ProcessIdValue) {
        return $false
    }

    try {
        Get-Process `
            -Id ([int]$ProcessIdValue) `
            -ErrorAction Stop |
            Out-Null

        return $true
    }
    catch {
        return $false
    }
}

function Test-Port {

    param(
        [string]$HostName,
        [int]$Port
    )

    try {
        return [bool](Test-NetConnection `
            -ComputerName $HostName `
            -Port $Port `
            -InformationLevel Quiet `
            -WarningAction SilentlyContinue)
    }
    catch {
        return $false
    }
}

function Get-ListeningProcessId {

    param([int]$Port)

    try {
        $connection = Get-NetTCPConnection `
            -LocalPort $Port `
            -State Listen `
            -ErrorAction SilentlyContinue |
            Select-Object -First 1

        if ($connection) {
            return [int]$connection.OwningProcess
        }

        return $null
    }
    catch {
        return $null
    }
}

function Stop-ProcessTree {

    param(
        [int]$ProcessIdValue
    )

    if (-not $ProcessIdValue) {
        return
    }

    try {

        $children = Get-CimInstance Win32_Process |
            Where-Object {
                $_.ParentProcessId -eq $ProcessIdValue
            }

        foreach ($child in $children) {
            Stop-ProcessTree `
                -ProcessIdValue ([int]$child.ProcessId)
        }

        if (Test-LocalProcess $ProcessIdValue) {

            Stop-Process `
                -Id $ProcessIdValue `
                -Force `
                -ErrorAction SilentlyContinue
        }
    }
    catch {
    }
}

# =====================================================================
# MOTO G7
# =====================================================================

function Invoke-MotoCommand {

    param([string]$Command)

    $target = "$MotoUser@$MotoHost"

    & ssh `
        -i $SshKey `
        -o IdentitiesOnly=yes `
        -o BatchMode=yes `
        -o ConnectTimeout=3 `
        -p $MotoPort `
        $target `
        $Command

    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao executar comando no Moto G7."
    }
}

function Get-SchedulerPid {

    $target = "$MotoUser@$MotoHost"

    $result = & ssh `
        -i $SshKey `
        -o IdentitiesOnly=yes `
        -o BatchMode=yes `
        -o ConnectTimeout=3 `
        -p $MotoPort `
        $target `
        "if [ -f $SchedulerPidFile ]; then cat $SchedulerPidFile; fi" `
        2>$null

    if ($LASTEXITCODE -ne 0) {
        return $null
    }

    $value = ($result | Out-String).Trim()

    if ($value -match "^\d+$") {
        return [int]$value
    }

    return $null
}

function Test-ProcessOnMoto {

    param($ProcessIdValue)

    if (-not $ProcessIdValue) {
        return $false
    }

    $target = "$MotoUser@$MotoHost"

    & ssh `
        -i $SshKey `
        -o IdentitiesOnly=yes `
        -o BatchMode=yes `
        -o ConnectTimeout=3 `
        -p $MotoPort `
        $target `
        "kill -0 $ProcessIdValue 2>/dev/null" `
        2>$null

    return ($LASTEXITCODE -eq 0)
}

# =====================================================================
# OLLAMA
# =====================================================================

function Start-Ollama {

    if (Test-Port "127.0.0.1" $OllamaPort) {

        return [pscustomobject]@{
            ProcessId = Get-ListeningProcessId $OllamaPort
            Owned = $false
        }
    }

    if (-not (Test-Path $OllamaExe)) {
        throw "Ollama não encontrado: $OllamaExe"
    }

    $process = Start-Process `
        -FilePath $OllamaExe `
        -ArgumentList "serve" `
        -WindowStyle Hidden `
        -RedirectStandardOutput $OllamaLog `
        -RedirectStandardError $OllamaErrorLog `
        -PassThru

    for ($attempt = 1; $attempt -le 30; $attempt++) {

        if (Test-Port "127.0.0.1" $OllamaPort) {

            $listeningPid = Get-ListeningProcessId $OllamaPort

            if (-not $listeningPid) {
                $listeningPid = $process.Id
            }

            return [pscustomobject]@{
                ProcessId = $listeningPid
                Owned = $true
            }
        }

        Start-Sleep -Seconds 1
    }

    Stop-ProcessTree `
        -ProcessIdValue $process.Id

    throw `
        "Ollama iniciou, mas a porta 11434 não abriu em até 30 segundos."
}

# =====================================================================
# MONEYPRINTER
# =====================================================================

function Start-Mpt {

    if (Test-Port "127.0.0.1" $MptPort) {

        return [pscustomobject]@{
            ProcessId = Get-ListeningProcessId $MptPort
            Owned = $false
        }
    }

    if (-not (Test-Path $MptPython)) {
        throw "Python do MoneyPrinter não encontrado: $MptPython"
    }

    if (-not (Test-Path $MptMain)) {
        throw "main.py não encontrado: $MptMain"
    }

    $process = Start-Process `
        -FilePath $MptPython `
        -ArgumentList "main.py" `
        -WorkingDirectory $MptRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $MptLog `
        -RedirectStandardError $MptErrorLog `
        -PassThru

    for ($attempt = 1; $attempt -le 30; $attempt++) {

        if (Test-Port "127.0.0.1" $MptPort) {

            $listeningPid = Get-ListeningProcessId $MptPort

            if (-not $listeningPid) {
                $listeningPid = $process.Id
            }

            return [pscustomobject]@{
                ProcessId = $listeningPid
                Owned = $true
            }
        }

        Start-Sleep -Seconds 1
    }

    Stop-ProcessTree `
        -ProcessIdValue $process.Id

    throw `
        "MoneyPrinter iniciou, mas a porta 8080 não abriu em até 30 segundos."
}

# =====================================================================
# WATCHER
# =====================================================================

function Start-Watcher {

    if (Test-Port "127.0.0.1" $WatcherPort) {

        return [pscustomobject]@{
            ProcessId = Get-ListeningProcessId $WatcherPort
            Owned = $false
        }
    }

    if (-not (Test-Path $WatcherScriptPath)) {
        throw "Watcher não encontrado: $WatcherScriptPath"
    }

    $process = Start-Process `
        -FilePath "python" `
        -ArgumentList "`"$WatcherScriptPath`"" `
        -WorkingDirectory $AutomationRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $WatcherLog `
        -RedirectStandardError $WatcherErrorLog `
        -PassThru

    for ($attempt = 1; $attempt -le 30; $attempt++) {

        if (Test-Port "127.0.0.1" $WatcherPort) {

            $listeningPid = Get-ListeningProcessId $WatcherPort

            if (-not $listeningPid) {
                $listeningPid = $process.Id
            }

            return [pscustomobject]@{
                ProcessId = $listeningPid
                Owned = $true
            }
        }

        Start-Sleep -Seconds 1
    }

    Stop-ProcessTree `
        -ProcessIdValue $process.Id

    throw `
        "Watcher iniciou, mas a porta 8081 não abriu em até 30 segundos."
}

# =====================================================================
# SCHEDULER
# =====================================================================

function Start-Scheduler {

    $existingPid = Get-SchedulerPid

    if (Test-ProcessOnMoto $existingPid) {

        return [pscustomobject]@{
            ProcessId = $existingPid
            Owned = $false
        }
    }

    $target = "$MotoUser@$MotoHost"

    $remoteCommand = @"
rm -f $SchedulerPidFile
nohup python $SchedulerScript > ~/video_automation_scheduler.log 2>&1 &
echo `$! > $SchedulerPidFile
"@

    & ssh `
        -i $SshKey `
        -o IdentitiesOnly=yes `
        -o BatchMode=yes `
        -o ConnectTimeout=3 `
        -p $MotoPort `
        $target `
        $remoteCommand

    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao iniciar o Scheduler no Moto G7."
    }

    Start-Sleep -Seconds 2

    $schedulerPid = Get-SchedulerPid

    if (-not (Test-ProcessOnMoto $schedulerPid)) {
        throw "Scheduler não permaneceu ativo no Moto G7."
    }

    return [pscustomobject]@{
        ProcessId = $schedulerPid
        Owned = $true
    }
}

function Stop-Scheduler {

    $schedulerPid = Get-SchedulerPid

    if (Test-ProcessOnMoto $schedulerPid) {

        Invoke-MotoCommand `
            "kill $schedulerPid; rm -f $SchedulerPidFile"

        Write-Host `
            "Scheduler OFFLINE (PID $schedulerPid)." `
            -ForegroundColor Yellow
    }
    else {

        try {
            Invoke-MotoCommand `
                "rm -f $SchedulerPidFile"
        }
        catch {
        }
    }
}

# =====================================================================
# STATUS
# =====================================================================

function Show-Status {

    $state = Read-ControlState

    $pipeline = if ($state.pipeline -eq "ON") {
        "ON"
    }
    else {
        "OFF"
    }

    $ollamaOnline = Test-Port `
        "127.0.0.1" `
        $OllamaPort

    $mptOnline = Test-Port `
        "127.0.0.1" `
        $MptPort

    $watcherOnline = Test-Port `
        "127.0.0.1" `
        $WatcherPort

    $schedulerOnline = Test-ProcessOnMoto `
        (Get-SchedulerPid)

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "       VIDEO AUTOMATION - PIPELINE" -ForegroundColor Cyan
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""

    Write-Host `
        "Pipeline  : $pipeline" `
        -ForegroundColor $(if ($pipeline -eq "ON") {
            "Green"
        } else {
            "Yellow"
        })

    Write-Host `
        ("Ollama    : " + $(if ($ollamaOnline) {
            "ONLINE :11434"
        } else {
            "OFFLINE"
        })) `
        -ForegroundColor $(if ($ollamaOnline) {
            "Green"
        } else {
            "Yellow"
        })

    Write-Host `
        ("MPT :8080 : " + $(if ($mptOnline) {
            "ONLINE"
        } else {
            "OFFLINE"
        })) `
        -ForegroundColor $(if ($mptOnline) {
            "Green"
        } else {
            "Yellow"
        })

    Write-Host `
        ("Watcher   : " + $(if ($watcherOnline) {
            "ONLINE :8081"
        } else {
            "OFFLINE"
        })) `
        -ForegroundColor $(if ($watcherOnline) {
            "Green"
        } else {
            "Yellow"
        })

    Write-Host `
        ("Scheduler : " + $(if ($schedulerOnline) {
            "ONLINE"
        } else {
            "OFFLINE"
        })) `
        -ForegroundColor $(if ($schedulerOnline) {
            "Green"
        } else {
            "Yellow"
        })

    Write-Host ""
}

# =====================================================================
# ON
# =====================================================================

function Start-Pipeline {

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host "       VIDEO AUTOMATION - ON" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""

    $ollama = $null
    $mpt = $null
    $watcher = $null
    $scheduler = $null

    try {

        # 1. Ollama
        $ollama = Start-Ollama

        if ($ollama.Owned) {
            Write-Host `
                "Ollama iniciado (PID $($ollama.ProcessId))." `
                -ForegroundColor Green
        }
        else {
            Write-Host `
                "Ollama já estava ONLINE." `
                -ForegroundColor Green
        }

        # 2. MoneyPrinter
        $mpt = Start-Mpt

        if ($mpt.Owned) {
            Write-Host `
                "MoneyPrinter iniciado (PID $($mpt.ProcessId))." `
                -ForegroundColor Green
        }
        else {
            Write-Host `
                "MoneyPrinter já estava ONLINE." `
                -ForegroundColor Green
        }

        # 3. Watcher
        $watcher = Start-Watcher

        if ($watcher.Owned) {
            Write-Host `
                "Watcher iniciado (PID $($watcher.ProcessId))." `
                -ForegroundColor Green
        }
        else {
            Write-Host `
                "Watcher já estava ONLINE." `
                -ForegroundColor Green
        }

        # 4. Scheduler
        $scheduler = Start-Scheduler

        if ($scheduler.Owned) {
            Write-Host `
                "Scheduler iniciado (PID $($scheduler.ProcessId))." `
                -ForegroundColor Green
        }
        else {
            Write-Host `
                "Scheduler já estava ONLINE." `
                -ForegroundColor Green
        }

        # Só agora o estado passa para ON.
        Write-ControlState `
            -Pipeline "ON" `
            -OllamaPid $ollama.ProcessId `
            -MptPid $mpt.ProcessId `
            -WatcherPid $watcher.ProcessId `
            -SchedulerPid $scheduler.ProcessId `
            -OllamaOwned $ollama.Owned `
            -MptOwned $mpt.Owned `
            -WatcherOwned $watcher.Owned `
            -SchedulerOwned $scheduler.Owned

        Write-Host ""
        Write-Host `
            "Pipeline ligada. Pode fechar esta janela." `
            -ForegroundColor Green
    }
    catch {

        Write-Host ""
        Write-Host `
            "ERRO AO LIGAR PIPELINE" `
            -ForegroundColor Red
        Write-Host ""
        Write-Host `
            $_.Exception.Message `
            -ForegroundColor Red
        Write-Host ""

        # Rollback somente do que o ON desta execução iniciou.

        if ($scheduler -and $scheduler.Owned) {
            try {
                Stop-Scheduler
            }
            catch {}
        }

        if ($watcher -and $watcher.Owned) {
            Stop-ProcessTree `
                -ProcessIdValue $watcher.ProcessId
        }

        if ($mpt -and $mpt.Owned) {
            Stop-ProcessTree `
                -ProcessIdValue $mpt.ProcessId
        }

        if ($ollama -and $ollama.Owned) {
            Stop-ProcessTree `
                -ProcessIdValue $ollama.ProcessId
        }

        Write-ControlState `
            -Pipeline "OFF" `
            -OllamaPid $null `
            -MptPid $null `
            -WatcherPid $null `
            -SchedulerPid $null `
            -OllamaOwned $false `
            -MptOwned $false `
            -WatcherOwned $false `
            -SchedulerOwned $false

        throw
    }
}

# =====================================================================
# OFF
# =====================================================================

function Stop-Pipeline {

    $state = Read-ControlState

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Yellow
    Write-Host "       VIDEO AUTOMATION - OFF" -ForegroundColor Yellow
    Write-Host "==========================================" -ForegroundColor Yellow
    Write-Host ""

    # 1. Scheduler
    if (Get-SchedulerPid) {

        try {
            Stop-Scheduler
        }
        catch {
            Write-Host `
                "Aviso Scheduler: $($_.Exception.Message)" `
                -ForegroundColor Yellow
        }
    }
    else {
        Write-Host `
            "Scheduler mantido: não foi iniciado por este controlador." `
            -ForegroundColor DarkYellow
    }

    # 2. Watcher
    if ((Get-ListeningProcessId $WatcherPort)) {

        $watcherPid = Get-ListeningProcessId $WatcherPort

        Stop-ProcessTree `
            -ProcessIdValue $watcherPid

        Write-Host `
            "Watcher OFFLINE (PID $($state.watcher_pid))." `
            -ForegroundColor Yellow
    }
    else {
        Write-Host `
            "Watcher mantido: não foi iniciado por este controlador." `
            -ForegroundColor DarkYellow
    }

    # 3. MoneyPrinter
    if ((Get-ListeningProcessId $MptPort)) {

        $mptPid = Get-ListeningProcessId $MptPort

        Stop-ProcessTree `
            -ProcessIdValue $mptPid

        Write-Host `
            "MoneyPrinter OFFLINE (PID $($state.mpt_pid))." `
            -ForegroundColor Yellow
    }
    else {
        Write-Host `
            "MoneyPrinter mantido: não foi iniciado por este controlador." `
            -ForegroundColor DarkYellow
    }

    # 4. Ollama
    if ((Get-ListeningProcessId $OllamaPort)) {

        $ollamaPid = Get-ListeningProcessId $OllamaPort

        Stop-ProcessTree `
            -ProcessIdValue $ollamaPid

        Write-Host `
            "Ollama OFFLINE (PID $($state.ollama_pid))." `
            -ForegroundColor Yellow
    }
    else {
        Write-Host `
            "Ollama mantido: não foi iniciado por este controlador." `
            -ForegroundColor DarkYellow
    }

    Write-ControlState `
        -Pipeline "OFF" `
        -OllamaPid $null `
        -MptPid $null `
        -WatcherPid $null `
        -SchedulerPid $null `
        -OllamaOwned $false `
        -MptOwned $false `
        -WatcherOwned $false `
        -SchedulerOwned $false

    # =================================================================
    # RESET OPERACIONAL
    #
    # O OFF encerra tambem a execucao operacional atual.
    # O historico acumulado permanece preservado.
    # =================================================================

    try {

        Invoke-MotoCommand `
            "python ~/video_automation/bin/pipeline_reset.py operational"

        Write-Host `
            "Reset operacional concluido. Historico preservado." `
            -ForegroundColor Green
    }
    catch {

        Write-Host `
            "AVISO: Pipeline desligada, mas o reset operacional falhou." `
            -ForegroundColor Red

        Write-Host `
            $_.Exception.Message `
            -ForegroundColor Red
    }

    Write-Host ""
    Write-Host `
        "Pipeline desligada." `
        -ForegroundColor Yellow
}

# =====================================================================
# EXECUÇÃO
# =====================================================================

switch ($Action) {

    "ON" {
        Start-Pipeline
    }

    "OFF" {
        Stop-Pipeline
    }

    "STATUS" {
        Show-Status
    }
}
