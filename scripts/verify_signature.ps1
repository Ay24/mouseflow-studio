[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ExePath
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $ExePath)) {
    throw "Executable not found at '$ExePath'."
}

$resolvedExe = (Resolve-Path -LiteralPath $ExePath).Path
Write-Host "Verifying Authenticode signature for: $resolvedExe"

# 1. PowerShell Authenticode check (status, signer cert, RFC 3161 timestamp)
$sig = Get-AuthenticodeSignature -LiteralPath $resolvedExe
if ($sig.Status -ne [System.Management.Automation.SignatureStatus]::Valid) {
    throw "Authenticode signature verification failed. Status=$($sig.Status); Message=$($sig.StatusMessage)"
}
if ($null -eq $sig.SignerCertificate) {
    throw "Missing signer certificate on '$resolvedExe'."
}
if ($null -eq $sig.TimeStamperCertificate) {
    throw "Missing RFC 3161 timestamp certificate on '$resolvedExe'. Signed binaries must be timestamped."
}

Write-Host "  Status      : $($sig.Status)"
Write-Host "  Signer      : $($sig.SignerCertificate.Subject)"
Write-Host "  Issuer      : $($sig.SignerCertificate.Issuer)"
Write-Host "  Thumbprint  : $($sig.SignerCertificate.Thumbprint)"
Write-Host "  Timestamp   : $($sig.TimeStamperCertificate.Subject)"
Write-Host "  Digest Alg  : $($sig.SignerCertificate.SignatureAlgorithm.FriendlyName)"

# 2. Windows SDK signtool.exe /pa verification (verifies chain against Windows Default Authenticode Policy)
$sdkRoots = @(
    "${env:ProgramFiles(x86)}\Windows Kits\10\bin",
    "${env:ProgramFiles}\Windows Kits\10\bin"
)
$signtool = $null
foreach ($root in $sdkRoots) {
    if (Test-Path -LiteralPath $root) {
        $signtool = Get-ChildItem -Path $root -Filter "signtool.exe" -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match "\\x64\\signtool\.exe$" } |
            Sort-Object FullName -Descending |
            Select-Object -First 1 -ExpandProperty FullName
        if ($signtool) { break }
    }
}

if (-not $signtool) {
    throw "Windows SDK signtool.exe (x64) was not found. Cannot perform strict /pa policy verification."
}

& $signtool verify /pa /v "$resolvedExe"
if ($LASTEXITCODE -ne 0) {
    throw "signtool verify /pa failed with exit code $LASTEXITCODE."
}

Write-Host "Authenticode signature and RFC 3161 timestamp verified successfully."
