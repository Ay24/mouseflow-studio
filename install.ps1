$ErrorActionPreference = "Stop"

$repo = "Ay24/mouseflow-studio"
$branch = "main"
$archiveUrl = "https://github.com/$repo/archive/refs/heads/$branch.zip"
$installDir = Join-Path $env:LOCALAPPDATA "MouseFlowStudio"
$tempZip = Join-Path $env:TEMP "mouseflow-studio-src.zip"
$tempExtract = Join-Path $env:TEMP "mouseflow-studio-extract"

function Find-Python310Plus {
    $candidates = @()
    if (Get-Command "py" -ErrorAction SilentlyContinue) {
        try {
            $pyExe = & py -3 -c "import sys; print(sys.executable if sys.version_info >= (3, 10) else '')" 2>$null
            if ($pyExe -and (Test-Path $pyExe)) { return $pyExe.Trim() }
        } catch {}
    }
    if (Get-Command "python" -ErrorAction SilentlyContinue) {
        try {
            $pyExe = & python -c "import sys; print(sys.executable if sys.version_info >= (3, 10) else '')" 2>$null
            if ($pyExe -and (Test-Path $pyExe)) { return $pyExe.Trim() }
        } catch {}
    }
    $localPy = Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
    if ($localPy) { return $localPy }
    return $null
}

Write-Host "Installing MouseFlow Studio (Zero-.exe Python Runtime - No SmartScreen Warnings)..." -ForegroundColor Cyan

$pythonExe = Find-Python310Plus
if (-not $pythonExe) {
    Write-Host "Python 3.10+ not found. Installing Python 3.12 via winget..." -ForegroundColor Yellow
    if (-not (Get-Command "winget" -ErrorAction SilentlyContinue)) {
        throw "Python 3.10+ is required and winget is unavailable. Please install Python 3.12 from https://www.python.org/downloads/ and re-run."
    }
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements --silent
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    $pythonExe = Find-Python310Plus
    if (-not $pythonExe) {
        throw "Python installation completed, but python.exe was not detected in PATH. Please open a new PowerShell window and re-run."
    }
}
Write-Host "Using Python: $pythonExe" -ForegroundColor Green

Write-Host "Downloading MouseFlow Studio source from GitHub..." -ForegroundColor Cyan
if (Test-Path $tempZip) { Remove-Item -Force $tempZip }
if (Test-Path $tempExtract) { Remove-Item -Recurse -Force $tempExtract }
Invoke-WebRequest -Uri $archiveUrl -OutFile $tempZip -UseBasicParsing
Expand-Archive -Path $tempZip -DestinationPath $tempExtract -Force

$extractedRoot = Get-ChildItem -Path $tempExtract -Directory | Select-Object -First 1
if (-not $extractedRoot) {
    throw "Failed to extract MouseFlow Studio archive."
}

# Stop any running instance (either legacy .exe or pythonw script)
Get-Process -Name "MouseFlowStudio" -ErrorAction SilentlyContinue | Stop-Process -Force
Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe' OR Name = 'python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match "universal_mouse_studio\.py" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 400

if (Test-Path $installDir) {
    Remove-Item -Recurse -Force $installDir
}
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Copy-Item -Path (Join-Path $extractedRoot.FullName "*") -Destination $installDir -Recurse -Force
Remove-Item -Force $tempZip -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force $tempExtract -ErrorAction SilentlyContinue

Write-Host "Setting up isolated Python virtual environment..." -ForegroundColor Cyan
$venvDir = Join-Path $installDir ".venv"
& $pythonExe -m venv $venvDir
$venvPy = Join-Path $venvDir "Scripts\python.exe"
$venvPyw = Join-Path $venvDir "Scripts\pythonw.exe"
if (-not (Test-Path $venvPyw)) { $venvPyw = $venvPy }

& $venvPy -m pip install --upgrade pip --quiet
& $venvPy -m pip install "pystray>=0.19.5" "pillow>=10.0.0" --quiet

$appScript = Join-Path $installDir "app\universal_mouse_studio.py"
$iconPath = Join-Path $installDir "app\studio.ico"

# Create Start Menu shortcut (runs silently via pythonw.exe, no console window)
$wsh = New-Object -ComObject WScript.Shell
$startLink = Join-Path ([Environment]::GetFolderPath("StartMenu")) "Programs\MouseFlow Studio.lnk"
$sc = $wsh.CreateShortcut($startLink)
$sc.TargetPath = $venvPyw
$sc.Arguments = "`"$appScript`""
$sc.WorkingDirectory = $installDir
$sc.Description = "MouseFlow Studio - Universal Gesture & 3D Engine"
if (Test-Path $iconPath) { $sc.IconLocation = "$iconPath,0" }
$sc.Save()

Write-Host "`nMouseFlow Studio installed to: $installDir" -ForegroundColor Green
Write-Host "Start Menu shortcut created: MouseFlow Studio" -ForegroundColor Green
Write-Host "Launching MouseFlow Studio..." -ForegroundColor Cyan
Start-Process -FilePath $venvPyw -ArgumentList "`"$appScript`"" -WorkingDirectory $installDir
