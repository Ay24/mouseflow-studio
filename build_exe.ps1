$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --name MouseFlowStudio `
  --icon "$root\app\studio.ico" `
  --version-file "$root\app\version_info.txt" `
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

$exe = "$root\dist\MouseFlowStudio.exe"
$hash = (Get-FileHash -Path $exe -Algorithm SHA256).Hash.ToLower()
"$hash  MouseFlowStudio.exe" | Out-File -FilePath "$exe.sha256" -Encoding ascii

Write-Host "`nBuild complete: $exe"
Write-Host "SHA-256: $hash"
