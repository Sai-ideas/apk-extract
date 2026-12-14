# Portable Tools Directory

All analysis tools are kept portable inside this directory (gitignored binaries):

- `jdk/` — Portable Eclipse Temurin JRE/JDK 21 (runtime for `apktool` and `jadx`)
- `apktool/` — `apktool.jar` and `apktool.bat` (APK resource & smali decoder)
- `jadx/` — `jadx` CLI and `jadx-gui` (DEX to Java decompiler)
- `rg/` — `ripgrep` (`rg.exe`) for fast full-text search across extracted files
- `engines/` — Reserved for game-engine-specific tools installed on demand:
  - e.g. `engines/unity/` (AssetStudio, Il2CppDumper, ILSpy)
  - e.g. `engines/unreal/` (FModel / umodel)
  - e.g. `engines/cocos/` (Cocos asset unpackers)

Run `. .\scripts\env.ps1` in PowerShell to add all tools in this folder (plus system `7-Zip`) to your current session `PATH`.
