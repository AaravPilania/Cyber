# Create desktop shortcut for CIBER
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe = Join-Path $project "dist\CIBER\CIBER.exe"
if (-not (Test-Path $exe)) {
    $exe = "python.exe"
    $args = "`"$project\main.py`""
} else {
    $args = ""
}

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut("$env:USERPROFILE\Desktop\CIBER.lnk")
$shortcut.TargetPath = $exe
$shortcut.Arguments = $args
$shortcut.WorkingDirectory = $project
$shortcut.Description = "CIBER AI Desktop Assistant"
$shortcut.Save()
Write-Host "Desktop shortcut created: $($shortcut.FullName)"
