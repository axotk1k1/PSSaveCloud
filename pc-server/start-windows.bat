@echo off
rem PSSaveCloud: keep your PS5 saves on this computer (Windows). Double-click to start.
rem Shares one folder over WebDAV on your home network with rclone. Close the window to stop.
setlocal
set "PS5_PASSWORD="
set "PS5_SCRIPT=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s = Get-Content -Raw -LiteralPath $env:PS5_SCRIPT; Invoke-Expression ($s.Substring($s.LastIndexOf('#POWERSHELL#') + 12))"
pause
exit /b
#POWERSHELL#
$ErrorActionPreference = 'Stop'
$port = 8091
try {
    $here = Split-Path -Parent $env:PS5_SCRIPT
    $default = Join-Path $here 'PS5_Saves'
    $folder = Read-Host "Folder for your saves (press Enter for $default)"
    if (-not $folder) { $folder = $default }

    $password = $env:PS5_PASSWORD
    if (-not $password) { $password = Read-Host 'Password for the PS5 (press Enter to make one up)' }
    if (-not $password) {
        $letters = 'abcdefghjkmnpqrstuvwxyz23456789'
        $bytes = New-Object byte[] 8
        [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
        $password = -join ($bytes | ForEach-Object { $letters[$_ % $letters.Length] })
    }
    if ($password.Length -lt 6) { throw 'Use a password of at least 6 characters.' }
    New-Item -ItemType Directory -Force -Path (Join-Path $folder 'PS5Backups') | Out-Null

    # rclone: an installed one, a copy next to this script, or the official portable download.
    $local = Join-Path $here 'rclone\rclone.exe'
    $installed = Get-Command rclone.exe -ErrorAction SilentlyContinue
    if ($installed) { $rclone = $installed.Source }
    elseif (Test-Path -LiteralPath $local) { $rclone = $local }
    else {
        $answer = Read-Host 'rclone was not found. Download the official portable version from downloads.rclone.org? [Y/n]'
        if ($answer -match '^[nN]') { throw 'Install rclone from https://rclone.org/downloads/ and run this again.' }
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { $arch = 'arm64' }
        elseif ([Environment]::Is64BitOperatingSystem) { $arch = 'amd64' }
        else { $arch = '386' }
        $version = ((Invoke-WebRequest -UseBasicParsing 'https://downloads.rclone.org/version.txt').Content -split '\s+')[1]
        if ($version -notmatch '^v\d+\.\d+\.\d+$') { throw 'Unexpected answer from downloads.rclone.org' }
        $name = "rclone-$version-windows-$arch.zip"
        $base = "https://downloads.rclone.org/$version"
        $temp = Join-Path $env:TEMP ('pssavecloud-' + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $temp | Out-Null
        Write-Host "Downloading $name ..."
        Invoke-WebRequest -UseBasicParsing "$base/$name" -OutFile (Join-Path $temp $name)
        $sums = (Invoke-WebRequest -UseBasicParsing "$base/SHA256SUMS").Content
        if ($sums -is [byte[]]) { $sums = [Text.Encoding]::ASCII.GetString($sums) }
        $line = ($sums -split "`n") | Where-Object { $_.Trim().EndsWith(" $name") } | Select-Object -First 1
        if (-not $line) { throw 'No checksum is published for this download.' }
        $expected = ($line.Trim() -split '\s+')[0]
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $temp $name)).Hash -ne $expected) { throw 'The download is damaged (checksum mismatch).' }
        Expand-Archive -LiteralPath (Join-Path $temp $name) -DestinationPath $temp
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $local) | Out-Null
        Copy-Item -LiteralPath (Join-Path $temp "rclone-$version-windows-$arch\rclone.exe") -Destination $local
        Remove-Item -Recurse -Force -LiteralPath $temp
        $rclone = $local
    }

    # This computer's addresses on the home network.
    $addresses = @()
    try { $addresses = @(Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | ForEach-Object { $_.IPv4Address.IPAddress }) } catch {}
    if (-not $addresses) { $addresses = @([Net.Dns]::GetHostAddresses([Net.Dns]::GetHostName()) | ForEach-Object { $_.ToString() }) }
    $addresses = @($addresses | Where-Object { $_ -match '^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)' })
    if ($addresses) { $first = $addresses[0] } else { $first = '<IP-address-of-this-computer>' }

    Write-Host ''
    Write-Host '============================================================' -ForegroundColor Cyan
    Write-Host '  On your PS5 page: Cloud settings -> My PC. Enter:'
    Write-Host ''
    Write-Host "    URL:      http://${first}:$port/PS5Backups" -ForegroundColor Green
    Write-Host '    Login:    ps5' -ForegroundColor Green
    Write-Host "    Password: $password" -ForegroundColor Green
    Write-Host ''
    if ($addresses.Count -gt 1) { Write-Host "  Not working? This computer also has: $($addresses[1..($addresses.Count - 1)] -join ' ')" }
    Write-Host "  Saves are kept in: $folder"
    Write-Host '  Keep this window open. Close it to stop.'
    Write-Host '  If Windows asks about the firewall, allow access on Private networks.' -ForegroundColor Yellow
    Write-Host '============================================================' -ForegroundColor Cyan
    Write-Host ''
    & $rclone serve webdav $folder --addr ":$port" --user ps5 --pass $password
}
catch {
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
}
