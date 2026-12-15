<#
Start the play build in its window, press keys in it, save pictures of the window, close it.

    powershell -File tools\build\window_test.ps1 -Out work\opfg-runtime\win1 -Steps "wait:6;shot:boot;key:F10;wait:1;shot:hidden"
    ... -ZakuroArgs "--state-load D:/some/fight.state" -Steps "wait:3;shot:a;hold:Digit4:400;wait:2;shot:b"

Needs ffmpeg on PATH (8.0 or later, a build with the gfxcapture filter) for the pictures; without a picture the
steps still run.

Steps, separated by ';':
    wait:SECONDS      shot:NAME (NAME.png in -Out)      key:KEY (a short press)      hold:KEY:MILLISECONDS
    down:KEY  up:KEY  ms:MILLISECONDS      a key pressed and let go in separate steps, for keys held together
    click:X,Y         the left mouse button pressed for a moment at that spot of the window's inside, in pixels
Keys are named as Zakuro's settings name them (KeyX, Digit4, Enter, ArrowUp, F10, Escape, ...).

Key presses are posted to the game's window itself, never typed into whatever has the keyboard, so this is
safe to run while somebody uses the PC. The pictures are of the game's window alone (never of the screen), and
the window is not kept over the others. It does open on the screen of whoever sits at the PC, with sound:
keep such a test short, and use the harness (drive.py) for anything that does not need the real window.
The pictures are game output: keep -Out under work\.
#>
param(
    [Parameter(Mandatory = $true)][string]$Out,
    [Parameter(Mandatory = $true)][string]$Steps,
    [string]$ZakuroArgs = '',
    [string]$Cmd = ''
)
$ErrorActionPreference = 'Stop'
if (-not $Cmd) { $Cmd = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) '..\..\dist\Play One Piece.cmd' }
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Win {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int t, uint flags);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@

# scan codes (set 1); 0x100 marks an extended key
$scan = @{
    Escape = 0x01; Enter = 0x1C; Backspace = 0x0E; Tab = 0x0F; Space = 0x39
    Digit1 = 0x02; Digit2 = 0x03; Digit3 = 0x04; Digit4 = 0x05; Digit5 = 0x06
    Digit6 = 0x07; Digit7 = 0x08; Digit8 = 0x09; Digit9 = 0x0A; Digit0 = 0x0B
    KeyQ = 0x10; KeyW = 0x11; KeyE = 0x12; KeyR = 0x13; KeyT = 0x14; KeyI = 0x17
    KeyA = 0x1E; KeyS = 0x1F; KeyD = 0x20; KeyF = 0x21; KeyG = 0x22; KeyH = 0x23; KeyJ = 0x24; KeyK = 0x25; KeyL = 0x26
    KeyZ = 0x2C; KeyX = 0x2D; KeyC = 0x2E; KeyV = 0x2F
    F1 = 0x3B; F5 = 0x3F; F8 = 0x42; F9 = 0x43; F10 = 0x44; F11 = 0x57
    ArrowUp = 0x148; ArrowLeft = 0x14B; ArrowRight = 0x14D; ArrowDown = 0x150
}

function Send-Key([IntPtr]$h, [string]$name, [bool]$down) {
    if (-not $scan.ContainsKey($name)) { throw "unknown key $name" }
    $code = $scan[$name]
    $ext = [int](($code -band 0x100) -ne 0)
    $sc = $code -band 0xFF
    $vk = [Win]::MapVirtualKey($sc, 1)
    if ($ext) { $vk = @{ 0x48 = 0x26; 0x4B = 0x25; 0x4D = 0x27; 0x50 = 0x28 }[$sc] }
    $l = 1 -bor ($sc -shl 16) -bor ($ext -shl 24)
    if ($down) { [void][Win]::PostMessage($h, 0x100, [IntPtr]$vk, [IntPtr]$l) }
    else { [void][Win]::PostMessage($h, 0x101, [IntPtr]$vk, [IntPtr]([int64]$l -bor 0xC0000000L)) }
}

function Save-Shot([IntPtr]$h, [string]$path) {
    # The game's window alone, through Windows.Graphics.Capture (ffmpeg's gfxcapture): what the window draws,
    # whatever lies over it, and nothing else of the screen. (PrintWindow and GDI give a blank picture for a
    # window Vulkan presents; a grab of the screen, as this script did before, also shows what the person at
    # the PC has open, so it is not used any more.)
    $grab = "gfxcapture=hwnd=$([uint64][int64]$h):capture_cursor=0:display_border=0,hwdownload,format=bgra"
    $ffmpeg = Start-Process ffmpeg -ArgumentList '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', $grab, '-frames:v', '1', ('"' + $path + '"') -WindowStyle Hidden -PassThru
    if (-not $ffmpeg.WaitForExit(8000)) {
        Stop-Process -Id $ffmpeg.Id -Confirm:$false
        Write-Warning "no picture $path, the window gave no frame in 8 s (is it minimised?)"
    }
}

[void][Win]::SetProcessDPIAware()
New-Item -ItemType Directory -Force $Out | Out-Null
$Out = (Resolve-Path $Out).Path
$before = @(Get-Process zakuro -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
# the .cmd passes OPFG_PLAY_ARGS on to Zakuro: no quoting of arguments through cmd /c
$env:OPFG_PLAY_ARGS = $ZakuroArgs
Start-Process -FilePath $env:ComSpec -ArgumentList '/c', ('"' + (Resolve-Path $Cmd).Path + '"') -WindowStyle Hidden
$p = $null
foreach ($try in 1..40) {
    Start-Sleep -Milliseconds 250
    $p = Get-Process zakuro -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($p) { break }
}
if (-not $p) { throw "the game's window did not come up" }
try {
    $h = $p.MainWindowHandle
    foreach ($step in $Steps.Split(';') | Where-Object { $_.Trim() }) {
        $part = $step.Trim().Split(':')
        switch ($part[0]) {
            'wait' { Start-Sleep -Milliseconds ([int]([double]$part[1] * 1000)) }
            'shot' { Save-Shot $h (Join-Path $Out ($part[1] + '.png')) }
            'key' { Send-Key $h $part[1] $true; Start-Sleep -Milliseconds 120; Send-Key $h $part[1] $false }
            'hold' { Send-Key $h $part[1] $true; Start-Sleep -Milliseconds ([int]$part[2]); Send-Key $h $part[1] $false }
            'down' { Send-Key $h $part[1] $true }
            'up' { Send-Key $h $part[1] $false }
            'ms' { Start-Sleep -Milliseconds ([int]$part[1]) }
            'click' {
                # posted to the window like the keys: the pointer of whoever sits at the PC does not move
                $xy = $part[1].Split(',')
                $at = [IntPtr](([int]$xy[1] -shl 16) -bor ([int]$xy[0] -band 0xFFFF))
                [void][Win]::PostMessage($h, 0x200, [IntPtr]0, $at)
                Start-Sleep -Milliseconds 60
                [void][Win]::PostMessage($h, 0x201, [IntPtr]1, $at)
                Start-Sleep -Milliseconds 150
                [void][Win]::PostMessage($h, 0x202, [IntPtr]0, $at)
            }
            default { throw "unknown step $step" }
        }
        $p.Refresh()
        if ($p.HasExited) { throw "the game closed during '$step'" }
    }
    $p.Refresh()
    "title: $($p.MainWindowTitle)"
}
finally {
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Confirm:$false }
}
