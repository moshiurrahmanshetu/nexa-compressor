# Creates "Nexa Compressor" shortcuts on the Desktop and in the Start Menu.
# Run once:  powershell -ExecutionPolicy Bypass -File scripts\create_desktop_shortcut.ps1
$ErrorActionPreference = "Stop"
$root   = Split-Path -Parent $PSScriptRoot          # project root
$bat    = Join-Path $root "scripts\launch_nexa.bat"
$ico    = Join-Path $root "resources\icons\nexa_compressor.ico"
$name   = "Nexa Compressor"

if (-not (Test-Path $bat))  { throw "Launcher not found: $bat" }
if (-not (Test-Path $ico))  { throw "Icon not found: $ico" }

$desktop = [Environment]::GetFolderPath("Desktop")
$start   = [Environment]::GetFolderPath("Programs")
New-Item -ItemType Directory -Force -Path $start | Out-Null

$shell = New-Object -ComObject WScript.Shell
foreach ($dir in @($desktop, $start)) {
    $lnkPath = Join-Path $dir "$name.lnk"
    $lnk = $shell.CreateShortcut($lnkPath)
    $lnk.TargetPath       = $bat
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation     = "$ico,0"
    $lnk.Description      = "Nexa Compressor - offline image compression"
    $lnk.Save()
    Write-Host "Created: $lnkPath"
}
Write-Host "Done. Double-click the Desktop shortcut to launch Nexa Compressor."
