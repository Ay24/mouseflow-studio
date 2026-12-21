[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$SignedDir,

    [Parameter(Mandatory = $true)]
    [string]$OutputDir
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $SignedDir)) {
    throw "Signed distribution directory not found: '$SignedDir'."
}

$exePath = Join-Path $SignedDir "MouseFlowStudio.exe"
if (-not (Test-Path -LiteralPath $exePath)) {
    throw "Signed MouseFlowStudio.exe not found in '$SignedDir'."
}

# Enforce signature verification before packaging
& (Join-Path $PSScriptRoot "verify_signature.ps1") -ExePath $exePath

if (Test-Path -LiteralPath $OutputDir) {
    Remove-Item -LiteralPath $OutputDir -Recurse -Force
}
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null

$releaseExe = Join-Path $OutputDir "MouseFlowStudio.exe"
$releaseZip = Join-Path $OutputDir "MouseFlowStudio-win64.zip"

Copy-Item -LiteralPath $exePath -Destination $releaseExe -Force
Compress-Archive -Path (Join-Path $SignedDir "*") -DestinationPath $releaseZip -CompressionLevel Optimal

$exeHash = (Get-FileHash -LiteralPath $releaseExe -Algorithm SHA256).Hash.ToLower()
$zipHash = (Get-FileHash -LiteralPath $releaseZip -Algorithm SHA256).Hash.ToLower()

"$exeHash  MouseFlowStudio.exe" | Out-File -FilePath "$releaseExe.sha256" -Encoding ascii
"$zipHash  MouseFlowStudio-win64.zip" | Out-File -FilePath "$releaseZip.sha256" -Encoding ascii

@(
    "$exeHash  MouseFlowStudio.exe"
    "$zipHash  MouseFlowStudio-win64.zip"
) | Out-File -FilePath (Join-Path $OutputDir "SHA256SUMS.txt") -Encoding ascii

Write-Host "Packaged signed release assets in '$OutputDir':"
Write-Host "  MouseFlowStudio.exe        SHA-256: $exeHash"
Write-Host "  MouseFlowStudio-win64.zip  SHA-256: $zipHash"
