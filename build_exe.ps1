$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

python -m PyInstaller --noconfirm --clean --onedir --windowed --upx-disable `
  --name MouseFlowStudio `
  --icon "$root\app\studio.ico" `
  --version-file "$root\app\version_info.txt" `
  --manifest "$root\app\app.manifest" `
  --distpath "$root\dist" `
  --workpath "$root\build" `
  --specpath "$root\app" `
  --add-data "$root\web\index.html;web" `
  --add-data "$root\web\mouse.glb;web" `
  --add-data "$root\web\three.min.js;web" `
  --add-data "$root\web\GLTFLoader.js;web" `
  --add-data "$root\web\OrbitControls.js;web" `
  --add-data "$root\web\models;web\models" `
  --add-data "$root\web\images;web\images" `
  "$root\app\universal_mouse_studio.py"

$dir = "$root\dist\MouseFlowStudio"
$zip = "$root\dist\MouseFlowStudio-win64.zip"
if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path "$dir\*" -DestinationPath $zip -CompressionLevel Optimal

$hash = (Get-FileHash -Path $zip -Algorithm SHA256).Hash.ToLower()
"$hash  MouseFlowStudio-win64.zip" | Out-File -FilePath "$zip.sha256" -Encoding ascii

Write-Host "`nBuild complete: $dir\MouseFlowStudio.exe"
Write-Host "Archive: $zip"
Write-Host "SHA-256: $hash"
