$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --name UniversalMouseStudio `
  --icon "$root\app\studio.ico" `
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

Write-Host "`nBuild complete: $root\dist\UniversalMouseStudio.exe"
