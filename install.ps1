$ErrorActionPreference = "Stop"

$repo = "Ay24/mouseflow-studio"
$installDir = Join-Path $env:LOCALAPPDATA "MouseFlowStudio"
$tempZip = Join-Path $env:TEMP "MouseFlowStudio-win64.zip"
$tempSha = Join-Path $env:TEMP "MouseFlowStudio-win64.zip.sha256"

Write-Host "Fetching latest MouseFlow Studio release from GitHub..." -ForegroundColor Cyan
$release = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" -UseBasicParsing
$zipAsset = $release.assets | Where-Object { $_.name -eq "MouseFlowStudio-win64.zip" } | Select-Object -First 1
$shaAsset = $release.assets | Where-Object { $_.name -eq "MouseFlowStudio-win64.zip.sha256" } | Select-Object -First 1

if (-not $zipAsset) {
    throw "Could not find MouseFlowStudio-win64.zip in latest release."
}

Invoke-WebRequest -Uri $zipAsset.browser_download_url -OutFile $tempZip -UseBasicParsing
if ($shaAsset) {
    Invoke-WebRequest -Uri $shaAsset.browser_download_url -OutFile $tempSha -UseBasicParsing
    $expected = ((Get-Content $tempSha -Raw).Trim() -split "\s+")[0].ToLower()
    $actual = (Get-FileHash -Path $tempZip -Algorithm SHA256).Hash.ToLower()
    if ($expected -ne $actual) {
        Remove-Item -Force $tempZip, $tempSha -ErrorAction SilentlyContinue
        throw "SHA-256 verification failed! Expected $expected, got $actual"
    }
    Write-Host "SHA-256 verified: $actual" -ForegroundColor Green
}

# Stop running instance if present
Get-Process -Name "MouseFlowStudio" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 400

if (Test-Path $installDir) {
    Remove-Item -Recurse -Force $installDir
}
New-Item -ItemType Directory -Force -Path $installDir | Out-Null
Expand-Archive -Path $tempZip -DestinationPath $installDir -Force
Remove-Item -Force $tempZip, $tempSha -ErrorAction SilentlyContinue

$exePath = Join-Path $installDir "MouseFlowStudio.exe"
if (-not (Test-Path $exePath)) {
    $nested = Join-Path $installDir "MouseFlowStudio\MouseFlowStudio.exe"
    if (Test-Path $nested) { $exePath = $nested }
}

# Create Start Menu shortcut
$wsh = New-Object -ComObject WScript.Shell
$startLink = Join-Path ([Environment]::GetFolderPath("StartMenu")) "Programs\MouseFlow Studio.lnk"
$sc = $wsh.CreateShortcut($startLink)
$sc.TargetPath = $exePath
$sc.WorkingDirectory = Split-Path $exePath -Parent
$sc.Description = "MouseFlow Studio - Universal Gesture & 3D Engine"
$sc.IconLocation = "$exePath,0"
$sc.Save()

Write-Host "`nInstalled MouseFlow Studio to: $exePath" -ForegroundColor Green
Write-Host "Launching MouseFlow Studio..." -ForegroundColor Cyan
Start-Process -FilePath $exePath
