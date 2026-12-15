# One Piece Casual between two PCs at home: what Host.cmd and Join.cmd run (made into a folder by
# tools\build\make_two_pcs.py). Everything this writes is in the folder `data` beside it.
# -Side host|join; -Address: the host PC's (join), or the address to open here (host: 127.0.0.1 is this PC alone)
param([string]$Side, [string]$Address = '', [int]$Port = 7970, [int]$GamePort = 0)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$hosting = $Side -eq 'host'
# the host's own part (its server and what it writes) is beside the game's folder, not in it: that one is copied
$mine = if ($hosting) { Join-Path (Split-Path -Parent $here) 'host' } else { $here }
$data = Join-Path $mine 'data'
$name = if ($hosting) { 'HostPC' } else { 'JoinPC' }
if (-not $GamePort) { $GamePort = if ($hosting) { $Port + 10 } else { $Port + 11 } }

function Stop-Here([string]$why) {
    Write-Host ''
    Write-Host $why -ForegroundColor Yellow
    exit 1
}

function Get-HomeAddress {
    # the address of the network card that has the way out: the one the other PC reaches
    $found = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1
    if ($found) { @($found.IPv4Address)[0].IPAddress }
}

function Test-Port([string]$to, [int]$number) {
    $client = New-Object Net.Sockets.TcpClient
    try {
        $wait = $client.BeginConnect($to, $number, $null, $null)
        return $wait.AsyncWaitHandle.WaitOne(1500) -and $client.Connected
    } catch { return $false } finally { $client.Close() }
}

Write-Host "One Piece: a Casual match between two PCs at home ($name)"
Write-Host ''
if ($hosting -and -not $Address) {
    Write-Host '  1  Try it on this PC alone: Join.cmd on this PC too, with the address 127.0.0.1'
    Write-Host '  2  Play with the other PC: this PC then takes connections from your home network while this window is open.'
    Write-Host '     Windows may ask about the firewall: allow it for private networks.'
    $answer = Read-Host '1 or 2'
    if ($answer -eq '1') { $Address = '127.0.0.1' }
    elseif ($answer -eq '2') {
        $Address = Get-HomeAddress
        if (-not $Address) { Stop-Here 'This PC has no home network address: is it connected?' }
    } else { Stop-Here 'Nothing was started.' }
}
if (-not $hosting -and -not $Address) {
    $Address = (Read-Host 'The address the host PC shows (like 192.168.1.20)').Trim()
}
$parsed = $null
if (-not [Net.IPAddress]::TryParse($Address, [ref]$parsed) -or $parsed.AddressFamily -ne 'InterNetwork') { Stop-Here "$Address is not an address." }
$alone = $Address -eq '127.0.0.1'

New-Item -ItemType Directory -Force -Path (Join-Path $data 'zakuro'), (Join-Path $data 'local') | Out-Null
$fingerprint = (Get-Content (Join-Path $here 'fingerprint.txt') -TotalCount 1).Trim()
$server = $null
$client = $null
try {
    if ($hosting) {
        if (Test-Port $Address $Port) { Stop-Here "Something on this PC uses port $Port already: is another Host window open?" }
        $serverFolder = Join-Path $mine 'server'
        Remove-Item (Join-Path $serverFolder 'match.sqlite*') -ErrorAction SilentlyContinue
        $settings = Get-Content (Join-Path $mine 'host.json') -Raw | ConvertFrom-Json
        $server = Start-Process -PassThru -WindowStyle Hidden -WorkingDirectory $settings.repo -FilePath $settings.python -ArgumentList @(
            '-m', 'server', '--host', $Address, '--port', $Port, '--udp-port', ($Port + 1), '--allow-same-ip',
            '--db', "`"$serverFolder\match.sqlite`"", '--log-file', "`"$serverFolder\server.log`"")
        for ($i = 0; $i -lt 60 -and -not (Test-Port $Address $Port); $i++) {
            if ($server.HasExited) { Stop-Here "The server did not start: see $serverFolder\server.log" }
            Start-Sleep -Milliseconds 250
        }
        Write-Host ''
        Write-Host "  On the other PC: Join.cmd, and this address:  $Address" -ForegroundColor Green
    } elseif (-not (Test-Port $Address $Port)) {
        Stop-Here ("The host PC does not answer at $Address. Is Host.cmd open there and is that the address it shows? " +
                   'Both PCs must be in the same home network, and the host PC''s firewall must let it in.')
    }

    # the same settings file every time, with what may have changed
    $ini = Join-Path $data 'opfg-launcher.ini'
    $loopback = if ($alone) { 'true' } else { 'false' }
    $play = (Join-Path $here 'Play.cmd').Replace('\', '/')
    [IO.File]::WriteAllText($ini, @"
[server]
address=$($Address):$Port
fingerprint=$fingerprint
auto_connect=true

[games]
op\exe=$play

[online]
region=eu
max_ping=0
delay=2
game_port=$GamePort
pick_in_game=true
search_again=false

[account]
remember=false

[dev]
udp_loopback=$loopback
background=true
"@)
    if (-not (Test-Path (Join-Path $data 'zakuro\settings.toml'))) {
        Copy-Item (Join-Path $here 'start\*') (Join-Path $data 'zakuro') -Recurse
    }
    $account = Join-Path $data 'account.txt'
    if (-not (Test-Path $account)) { [IO.File]::WriteAllText($account, [Guid]::NewGuid().ToString('N')) }
    $began = Get-Date
    $logs = Join-Path $data 'matches'
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $env:OPFG_DEV_PASSWORD = [IO.File]::ReadAllText($account)
    $env:OPFG_NO_ART_GRAB = '1'
    $env:APPDATA = $data
    $env:LOCALAPPDATA = Join-Path $data 'local'
    $env:OP_NET_LOG = Join-Path $logs ((Get-Date -Format 'yyyyMMdd-HHmmss') + '-{match}.log')
    $env:OPFG_KIT_DATA = Join-Path $data 'zakuro'
    Write-Host ''
    Write-Host '  The game starts. The first time it gets online play ready for about a quarter of a minute.'
    Write-Host '  On BOTH PCs: Down to Grand Online, A; CASUAL, A; pick a fighter and a stage for training. The search'
    Write-Host '  starts in training: when a match is found, A; then START, Yes, and a stage.'
    Write-Host '  Play as many matches as you like (REMATCH), then close the game on both PCs: this window then says'
    Write-Host '  whether both PCs saw the same fight.'
    $client = Start-Process -PassThru -NoNewWindow -FilePath (Join-Path $here 'client\OPFGOnline.exe') -ArgumentList @(
        '--config', "`"$ini`"", '--user', $name, '--register', '--play', 'op') -RedirectStandardOutput (Join-Path $data 'client.log')
    $client.WaitForExit()

    # what the two games told each other: each compares its memory with the other's twice a second
    Write-Host ''
    $played = 0; $bad = 0
    foreach ($file in (Get-ChildItem $logs -Filter '*.log' | Where-Object { $_.LastWriteTime -ge $began } | Sort-Object LastWriteTime)) {
        $hash = [Security.Cryptography.SHA256]::Create()
        $match = 0; $checks = 0; $frames = 0; $compared = 0
        $differs = $null; $over = @{}; $text = New-Object Text.StringBuilder; $codes = @{}
        foreach ($line in [IO.File]::ReadLines($file.FullName)) {
            if ($line -match '^m (\d+) ') { $match = [int]$Matches[1]; [void]$text.Clear() }
            elseif ($line.StartsWith('h ')) { [void]$text.Append($line).Append("`n"); $checks++ }
            elseif ($line -match '^# match (\d+) is over w/ (?:frame|end) (\d+)') {
                $over[$match] = [int]$Matches[2]
                # the checks up to the match's end: the same code on both PCs when they saw the same fight
                $end = [int]$Matches[2]
                $kept = ($text.ToString().Split("`n") | Where-Object { $_ -and [int]($_.Split(' ')[1]) -le $end }) -join "`n"
                $codes[$match] = [BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::ASCII.GetBytes($kept)), 0, 3).Replace('-', '')
            }
            elseif ($line -match 'DESYNC: the state b4 frame (\d+) ') { if ($null -eq $differs) { $differs = [int]$Matches[1] } }
            elseif ($line -match ', (\d+) hashes compared') { $compared = [int]$Matches[1] }
            elseif ($line -match '^# the session ends at tick \d+: (Refused|Failed)\("(.*)"\)') {
                $bad++
                Write-Host "THE TWO GAMES WOULD NOT PLAY: $($Matches[2])" -ForegroundColor Red
            }
        }
        if ($null -ne $differs) {
            $bad++
            Write-Host "NOT THE SAME FIGHT: match $match differs from frame $differs on ($([math]::Round($differs / 60, 1)) s into it)." -ForegroundColor Red
            Write-Host '  (They compare every 30 frames: the difference began in the 30 before that one.)'
            Write-Host "  For the report, from both PCs: $($file.FullName)"
        }
        foreach ($number in ($over.Keys | Sort-Object)) {
            if ($null -ne $differs -and $number -eq $match) { continue }
            $played++
            Write-Host "SAME FIGHT on both PCs: match $number, $($over[$number]) frames, check code $($codes[$number])." -ForegroundColor Green
        }
        if ($over.Count) { Write-Host "  ($compared times the two games compared all of the fight's memory)" }
    }
    if ($played) { Write-Host 'The other PC must show the same check codes.' }
    elseif (-not $bad) { Write-Host 'No match was played to its end.' -ForegroundColor Yellow }
    exit [int]($bad -gt 0)
} finally {
    if ($client -and -not $client.HasExited) { $client.Kill() }
    if ($server -and -not $server.HasExited) { $server.Kill() }
}
