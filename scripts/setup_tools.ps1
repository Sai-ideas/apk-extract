# One-command portable tool bootstrap for Windows (x64)
# Downloads Temurin JRE 21, apktool, jadx, and ripgrep into tools/
# Requires: 7-Zip at C:\Program Files\7-Zip\7z.exe (or on PATH)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ToolsDir = Join-Path $ProjectRoot "tools"
$TmpDir = Join-Path $ToolsDir "_tmp"
$Headers = @{ 'User-Agent' = 'apk-extract-setup' }

$z7 = "C:\Program Files\7-Zip\7z.exe"
if (-not (Test-Path $z7)) {
    $cmd7z = Get-Command 7z -ErrorAction SilentlyContinue
    if ($cmd7z) { $z7 = $cmd7z.Source } else { throw "7-Zip not found. Install 7-Zip first." }
}

foreach ($d in @("jdk", "apktool", "jadx", "rg", "engines", "_tmp")) {
    New-Item -ItemType Directory -Force -Path (Join-Path $ToolsDir $d) | Out-Null
}

Write-Host "1/4 Downloading Temurin JRE 21..."
$jreZip = Join-Path $TmpDir "jre21.zip"
Invoke-WebRequest -Uri "https://api.adoptium.net/v3/binary/latest/21/ga/windows/x64/jre/hotspot/normal/eclipse" -OutFile $jreZip -Headers $Headers
& $z7 x $jreZip "-o$TmpDir\jre_extract" -y | Out-Null
$jreInner = Get-ChildItem "$TmpDir\jre_extract" -Directory | Select-Object -First 1
Copy-Item -Path "$($jreInner.FullName)\*" -Destination (Join-Path $ToolsDir "jdk") -Recurse -Force

Write-Host "2/4 Downloading latest apktool..."
$apkRel = Invoke-RestMethod -Uri "https://api.github.com/repos/iBotPeaches/Apktool/releases/latest" -Headers $Headers
$apkAsset = $apkRel.assets | Where-Object { $_.name -match '^apktool_.*\.jar$' } | Select-Object -First 1
Invoke-WebRequest -Uri $apkAsset.browser_download_url -OutFile (Join-Path $ToolsDir "apktool\apktool.jar") -Headers $Headers

@"
@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "JAVA_EXE=%SCRIPT_DIR%..\jdk\bin\java.exe"
if not exist "%JAVA_EXE%" set "JAVA_EXE=java"
"%JAVA_EXE%" -Xmx2048m -Duser.language=en -Dfile.encoding=UTF8 -jar "%SCRIPT_DIR%apktool.jar" %*
endlocal
"@ | Set-Content -Path (Join-Path $ToolsDir "apktool\apktool.bat") -Encoding ASCII

Write-Host "3/4 Downloading latest jadx..."
$jadxRel = Invoke-RestMethod -Uri "https://api.github.com/repos/skylot/jadx/releases/latest" -Headers $Headers
$jadxAsset = $jadxRel.assets | Where-Object { $_.name -match '^jadx-[0-9.]+\.zip$' } | Select-Object -First 1
$jadxZip = Join-Path $TmpDir $jadxAsset.name
Invoke-WebRequest -Uri $jadxAsset.browser_download_url -OutFile $jadxZip -Headers $Headers
& $z7 x $jadxZip "-o$(Join-Path $ToolsDir 'jadx')" -y | Out-Null

Write-Host "4/4 Downloading latest ripgrep..."
$rgRel = Invoke-RestMethod -Uri "https://api.github.com/repos/BurntSushi/ripgrep/releases/latest" -Headers $Headers
$rgAsset = $rgRel.assets | Where-Object { $_.name -match 'x86_64-pc-windows-msvc\.zip$' } | Select-Object -First 1
$rgZip = Join-Path $TmpDir $rgAsset.name
Invoke-WebRequest -Uri $rgAsset.browser_download_url -OutFile $rgZip -Headers $Headers
& $z7 x $rgZip "-o$TmpDir\rg_extract" -y | Out-Null
$rgExe = Get-ChildItem "$TmpDir\rg_extract" -Filter "rg.exe" -Recurse | Select-Object -First 1
Copy-Item -Path $rgExe.FullName -Destination (Join-Path $ToolsDir "rg\rg.exe") -Force

Remove-Item -Path $TmpDir -Recurse -Force
Write-Host "Portable tools installed in $ToolsDir" -ForegroundColor Green
