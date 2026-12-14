# Dot-source this script to load local portable tools into PATH:
#   . .\scripts\env.ps1

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ToolsDir = Join-Path $ProjectRoot "tools"
$JdkDir = Join-Path $ToolsDir "jdk"

$PathsToAdd = @(
    (Join-Path $JdkDir "bin"),
    (Join-Path $ToolsDir "apktool"),
    (Join-Path $ToolsDir "jadx\bin"),
    (Join-Path $ToolsDir "rg"),
    "C:\Program Files\7-Zip"
)

if (Test-Path $JdkDir) {
    $env:JAVA_HOME = $JdkDir
}

foreach ($p in $PathsToAdd) {
    if ((Test-Path $p) -and ($env:PATH -notlike "*$p*")) {
        $env:PATH = "$p;$env:PATH"
    }
}

Write-Host "Loaded portable tools from $ToolsDir (JAVA_HOME=$env:JAVA_HOME)" -ForegroundColor Green
