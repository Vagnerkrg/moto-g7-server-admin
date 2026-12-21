# =====================================================================
# VIDEO_AUTOMATION MONITOR
# Painel somente leitura.
# Fonte oficial do estado operacional:
# MOTO G7 / dados/video_automation/monitor_state.json
# Nao inicia, nao para e nao altera processos.
# Layout fixo: 71 colunas.
# =====================================================================

$RefreshIntervalSeconds = 1
$TotalWidth = 71
$InnerWidth = $TotalWidth - 2

$AdminRoot = Split-Path -Parent $PSScriptRoot
$AutomationRoot = Join-Path $AdminRoot "VIDEO_AUTOMATION"
$ControlFile = Join-Path $AdminRoot "DADOS\CONTROL\pipeline-control.json"

$MoneyPrinterHost = "127.0.0.1"
$MoneyPrinterPort = 8080

$WatcherHost = "127.0.0.1"
$WatcherPort = 8081

$OllamaHost = "127.0.0.1"
$OllamaPort = 11434
$OllamaExe = "ollama.exe"

$MotoHost = "<MOTO_TAILSCALE_IP>"
$MotoUser = "<MOTO_USER>"
$MotoPort = <SSH_PORT>
$SshKey = "$env:USERPROFILE\.ssh\moto_g7_auto"

$RemoteStateFile = "~/video_automation/state/monitor_state.json"
$SchedulerHorario = "06:00"

# =====================================================================
# JSON
# =====================================================================

function Read-JsonFile {
    param(
        [string]$Path
    )

    try {
        if (-not (Test-Path $Path)) {
            return $null
        }

        $raw = Get-Content `
            $Path `
            -Raw `
            -Encoding UTF8

        if ([string]::IsNullOrWhiteSpace($raw)) {
            return $null
        }

        return ($raw | ConvertFrom-Json)
    }
    catch {
        return $null
    }
}

function Get-ControlState {

    $data = Read-JsonFile $ControlFile

    if ($null -eq $data) {
        return [pscustomobject]@{
            pipeline = "OFF"
            scheduler_pid = $null
        }
    }

    return $data
}

# =====================================================================
# CORRECAO DE TEXTO
# =====================================================================

function Repair-Mojibake {
    param(
        [AllowNull()]
        [string]$Text
    )

    if ([string]::IsNullOrWhiteSpace($Text)) {
        return $Text
    }

    try {
        $latin1 = [System.Text.Encoding]::GetEncoding(28591)
        $utf8 = [System.Text.Encoding]::UTF8

        $bytes = $latin1.GetBytes($Text)
        $fixed = $utf8.GetString($bytes)

        if ($fixed -match "?") {
            return $Text
        }

        return $fixed
    }
    catch {
        return $Text
    }
}

# =====================================================================
# LAYOUT
# =====================================================================

function Get-BoxLine {
    param(
        [AllowNull()]
        [string]$Content = ""
    )

    if ($null -eq $Content) {
        $Content = ""
    }

    $Content = [string]$Content

    if ($Content.Length -gt $InnerWidth) {
        $Content = $Content.Substring(0, $InnerWidth - 3) + "..."
    }

    if ($Content.Length -lt $InnerWidth) {
        $Content = $Content.PadRight($InnerWidth)
    }

    if ($Content.Length -gt $InnerWidth) {
        $Content = $Content.Substring(0, $InnerWidth)
    }

    return "¦$Content¦"
}

function Get-BoxTop {
    return "+" + ("-" * $InnerWidth) + "+"
}

function Get-BoxMid {
    return "¦" + ("-" * $InnerWidth) + "¦"
}

function Get-BoxBottom {
    return "+" + ("-" * $InnerWidth) + "+"
}

function Get-HeaderLine {
    param(
        [string]$Left,
        [string]$Right
    )

    $spaces = $InnerWidth - $Left.Length - $Right.Length

    if ($spaces -lt 1) {
        $spaces = 1
    }

    return Get-BoxLine (
        $Left + (" " * $spaces) + $Right
    )
}

# =====================================================================
# PORTAS
# =====================================================================

function Test-PortOpen {
    param(
        [string]$ComputerName,
        [int]$Port,
        [int]$TimeoutMs = 400
    )

    $client = $null

    try {
        $client = New-Object System.Net.Sockets.TcpClient

        $async = $client.BeginConnect(
            $ComputerName,
            $Port,
            $null,
            $null
        )

        $connected = $async.AsyncWaitHandle.WaitOne(
            $TimeoutMs,
            $false
        )

        return (
            $connected -and
            $client.Connected
        )
    }
    catch {
        return $false
    }
    finally {
        if ($client) {
            $client.Close()
        }
    }
}

# =====================================================================
# SCHEDULER
# =====================================================================

function Test-Scheduler {
    param(
        $ControlState
    )

    $schedulerPid = $ControlState.scheduler_pid

    if (-not $schedulerPid) {
        return $false
    }

    try {
        $target = "$MotoUser@$MotoHost"

        & ssh `
            -i $SshKey `
            -o IdentitiesOnly=yes `
            -o BatchMode=yes `
            -o ConnectTimeout=2 `
            -p $MotoPort `
            $target `
            "kill -0 $schedulerPid 2>/dev/null" `
            2>$null

        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
}

# =====================================================================
# ESTADO REMOTO
# =====================================================================

function Get-RemoteState {

    try {

        $target = "$MotoUser@$MotoHost"

        $raw = & ssh `
            -i $SshKey `
            -o IdentitiesOnly=yes `
            -o BatchMode=yes `
            -o ConnectTimeout=2 `
            -p $MotoPort `
            $target `
            "cat $RemoteStateFile 2>/dev/null" `
            2>$null

        if ($LASTEXITCODE -ne 0) {
            return $null
        }

        $text = ($raw -join "`n").Trim()

        if ([string]::IsNullOrWhiteSpace($text)) {
            return $null
        }

        return ($text | ConvertFrom-Json)
    }
    catch {
        return $null
    }
}

# =====================================================================
# SPINNER
# =====================================================================

function Get-SpinnerFrame {

    $frames = @(
        "?",
        "?",
        "?",
        "?",
        "?",
        "?",
        "?",
        "?",
        "?",
        "?"
    )

    $index = [int](
        [Math]::Floor(
            [DateTimeOffset]::Now.ToUnixTimeMilliseconds() / 180
        ) % $frames.Count
    )

    return $frames[$index]
}

function ProcessText {
    param(
        [string]$Value
    )

    if (
        [string]::IsNullOrWhiteSpace($Value) -or
        $Value -eq "IDLE"
    ) {
        return (Get-SpinnerFrame)
    }

    if ($Value -eq "OK") {
        return "? OK"
    }

    if ($Value -eq "ERRO") {
        return "? ERRO"
    }

    if ($Value -match '^PROGRESSO:(\d+)$') {
        return "$($matches[1])% $(Get-SpinnerFrame)"
    }

    if ($Value -eq "STARTING") {
        return "0% $(Get-SpinnerFrame)"
    }

    return $Value
}

# =====================================================================
# FRAME
# =====================================================================

function Build-Frame {

    $control = Get-ControlState
    $remote = Get-RemoteState

    $pipeline =
        if ($control.pipeline -eq "ON") {
            "ON"
        }
        else {
            "OFF"
        }

    $ollamaOnline = Test-PortOpen `
        $OllamaHost `
        $OllamaPort

    $mptOnline = Test-PortOpen `
        $MoneyPrinterHost `
        $MoneyPrinterPort

    $watcherOnline = Test-PortOpen `
        $WatcherHost `
        $WatcherPort

    $schedulerOnline = Test-Scheduler $control

    # -----------------------------------------------------------------
    # OLLAMA VERSION
    # -----------------------------------------------------------------

    $ollamaVersion = "—"

    try {

        if (Test-Path $OllamaExe) {

            $versionText =
                (& $OllamaExe --version 2>$null | Out-String).Trim()

            if ($versionText -match "(\d+\.\d+\.\d+)") {
                $ollamaVersion = "v$($matches[1])"
            }
        }
    }
    catch {
    }

    # -----------------------------------------------------------------
    # ESTADO REMOTO
    # -----------------------------------------------------------------

    $current = $null
    $process = $null
    $counts = $null
    $errors = $null

    if ($remote) {
        $current = $remote.active
        $process = $remote.process
        $counts = $remote.counts
        $errors = $remote.errors
    }

    $hasLastError = $false

    if (
        $errors -and
        $errors.last
    ) {
        $hasLastError = $true
    }

    # -----------------------------------------------------------------
    # STATUS GERAL
    # -----------------------------------------------------------------

    if ($pipeline -eq "OFF") {

        $statusGeral = "? PIPELINE DESLIGADA"
    }
    elseif (
        -not $ollamaOnline -or
        -not $mptOnline -or
        -not $watcherOnline -or
        -not $schedulerOnline -or
        $hasLastError
    ) {

        $statusGeral = "¦ ATENÇÃO"
    }
    else {

        $statusGeral = "? OPERACIONAL"
    }

    $lines =
        New-Object System.Collections.Generic.List[string]

    # -----------------------------------------------------------------
    # CABECALHO
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxTop))

    $lines.Add((
        Get-HeaderLine `
            " TELA DE MONITORAMENTO  " `
            ((Get-Date -Format "HH:mm:ss") + " ")
    ))

    $lines.Add((
        Get-BoxLine " status geral: $statusGeral"
    ))

    $lines.Add((Get-BoxMid))

    # -----------------------------------------------------------------
    # PIPELINE
    # -----------------------------------------------------------------

    $pipelineVisual =
        if ($pipeline -eq "ON") {
            "? ON"
        }
        else {
            "? OFF"
        }

    $lines.Add((
        Get-BoxLine (
            " PIPELINE        " +
            $pipelineVisual
        )
    ))

    $ollamaVisual =
        if ($ollamaOnline) {
            "? ON"
        }
        else {
            "? OFF"
        }

    $lines.Add((
        Get-BoxLine (
            " OLLAMA          " +
            $ollamaVisual +
            "   " +
            $ollamaVersion
        )
    ))

    $lines.Add((Get-BoxMid))

    # -----------------------------------------------------------------
    # SERVICOS
    # -----------------------------------------------------------------

    $lines.Add((
        Get-BoxLine " SERVIÇOS"
    ))

    $mptVisual =
        if ($mptOnline) {
            "? ONLINE"
        }
        else {
            "? OFFLINE"
        }

    $watcherVisual =
        if ($watcherOnline) {
            "? ONLINE"
        }
        else {
            "? OFFLINE"
        }

    $schedulerVisual =
        if ($schedulerOnline) {
            "? ONLINE"
        }
        else {
            "? OFFLINE"
        }

    $lines.Add((
        Get-BoxLine (
            "   MoneyPrinter   " +
            $mptVisual +
            "   :8080"
        )
    ))

    $lines.Add((
        Get-BoxLine (
            "   Watcher        " +
            $watcherVisual +
            "   :8081"
        )
    ))

    $lines.Add((
        Get-BoxLine (
            "   Scheduler(G7)  " +
            $schedulerVisual +
            "   próx " +
            $SchedulerHorario
        )
    ))

    # -----------------------------------------------------------------
    # TAREFA ATUAL
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxMid))
    $lines.Add((Get-BoxLine " TAREFA ATUAL"))

    if ($current) {

        $lines.Add((
            Get-BoxLine (
                "   ID       " +
                [string]$current.task_id
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Canal    " +
                [string]$current.channel
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Tema     " +
                [string]$current.theme
            )
        ))
    }
    else {

        $lines.Add((
            Get-BoxLine "   ID       -"
        ))

        $lines.Add((
            Get-BoxLine "   Canal    -"
        ))

        $lines.Add((
            Get-BoxLine "   Tema     -"
        ))
    }

    # -----------------------------------------------------------------
    # PROCESSO
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxMid))
    $lines.Add((Get-BoxLine " PROCESSO"))

    if ($current) {

        $lines.Add((
            Get-BoxLine (
                "   Pesquisa       - " +
                (ProcessText $process.research)
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Criação vídeo  - " +
                (ProcessText $process.creation)
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Pronto         - " +
                (ProcessText $process.ready)
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Publicação     - " +
                (ProcessText $process.publication)
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Publicado      - " +
                (ProcessText $process.published)
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   Limpeza        - " +
                (ProcessText $process.cleanup)
            )
        ))
    }
    else {

        $lines.Add((
            Get-BoxLine "   Pesquisa       - ?"
        ))

        $lines.Add((
            Get-BoxLine "   Criação vídeo  - ?"
        ))

        $lines.Add((
            Get-BoxLine "   Pronto         - ?"
        ))

        $lines.Add((
            Get-BoxLine "   Publicação     - ?"
        ))

        $lines.Add((
            Get-BoxLine "   Publicado      - ?"
        ))

        $lines.Add((
            Get-BoxLine "   Limpeza        - ?"
        ))
    }

    # -----------------------------------------------------------------
    # PUBLICACAO
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxMid))

    $lines.Add((
        Get-BoxLine " PUBLICAÇÃO"
    ))

    $lines.Add((
        Get-BoxLine (
            "   Plataforma     - " +
            $(if ($current) {
                "TikTok"
            }
            else {
                ""
            })
        )
    ))

    # -----------------------------------------------------------------
    # FILAS
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxMid))
    $lines.Add((Get-BoxLine " FILAS"))

    $producao =
        if ($counts) {
            [int]$counts.producao
        }
        else {
            0
        }

    $pendentes =
        if ($counts) {
            [int]$counts.pendentes
        }
        else {
            0
        }

    $concluidos =
        if ($counts) {
            [int]$counts.concluidos
        }
        else {
            0
        }

    $pronto =
        if ($counts) {
            [int]$counts.pronto
        }
        else {
            0
        }

    $upados =
        if ($counts) {
            [int]$counts.upados
        }
        else {
            0
        }

    $publicado =
        if ($counts) {
            [int]$counts.publicado
        }
        else {
            0
        }

    $lines.Add((
        Get-BoxLine (
            "   Produção      " +
            $producao.ToString().PadRight(8) +
            "Pendentes     " +
            $pendentes.ToString().PadRight(8) +
            "Concluídos    " +
            $concluidos
        )
    ))

    $lines.Add((
        Get-BoxLine (
            "   Pronto        " +
            $pronto.ToString().PadRight(8) +
            "Upados        " +
            $upados.ToString().PadRight(8) +
            "Publicado     " +
            $publicado
        )
    ))

    # -----------------------------------------------------------------
    # ERROS
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxMid))

    $errorCount =
        if ($errors) {
            [int]$errors.count
        }
        else {
            0
        }

    $lines.Add((
        Get-BoxLine (
            " ?   ERROS " +
            $errorCount
        )
    ))

    if ($hasLastError) {

        $last = $errors.last

        $tierText = "—"

        if (
            $null -ne $last.tier -and
            -not [string]::IsNullOrWhiteSpace(
                [string]$last.tier
            )
        ) {
            $tierText = [string]$last.tier
        }

        $stageText =
            Repair-Mojibake (
                [string]$last.stage
            )

        $messageText =
            Repair-Mojibake (
                [string]$last.message
            )

        if (
            [string]::IsNullOrWhiteSpace(
                $stageText
            )
        ) {
            $stageText = "—"
        }

        if (
            [string]::IsNullOrWhiteSpace(
                $messageText
            )
        ) {
            $messageText = "Erro sem descrição."
        }

        $lines.Add((
            Get-BoxLine (
                "   Tier " +
                $tierText +
                " — " +
                $stageText
            )
        ))

        $lines.Add((
            Get-BoxLine (
                "   " +
                $messageText
            )
        ))
    }
    else {

        $lines.Add((
            Get-BoxLine "   nenhum erro registrado"
        ))

        $lines.Add((
            Get-BoxLine " "
        ))
    }

    # -----------------------------------------------------------------
    # RODAPE
    # -----------------------------------------------------------------

    $lines.Add((Get-BoxMid))

    $lines.Add((
        Get-BoxLine (
            " Última leitura   " +
            (Get-Date -Format "HH:mm:ss")
        )
    ))

    $lines.Add((
        Get-BoxLine (
            " Próximo ciclo    " +
            $SchedulerHorario
        )
    ))

    $lines.Add((
        Get-BoxLine (
            " Atualização      " +
            $RefreshIntervalSeconds +
            "s"
        )
    ))

    $lines.Add((Get-BoxBottom))

    return $lines
}

# =====================================================================
# EXECUCAO
# =====================================================================

try {

    try {
        [Console]::OutputEncoding =
            [System.Text.Encoding]::UTF8
    }
    catch {
    }

    try {
        chcp 65001 > $null
    }
    catch {
    }

    [Console]::CursorVisible = $false

    Clear-Host

    while ($true) {

        $frame = Build-Frame

        [Console]::SetCursorPosition(0,0)

        foreach ($line in $frame) {
            Write-Host $line
        }

        Start-Sleep -Seconds $RefreshIntervalSeconds
    }
}
finally {

    [Console]::CursorVisible = $true
}
