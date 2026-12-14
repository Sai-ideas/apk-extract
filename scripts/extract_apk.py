"""Unpack APK / XAPK / APKS files from apks/ into matching extracted/<slug>/ folders,
compute SHA-256 provenance, handle XAPK split APKs / OBBs, and detect the game engine.

Usage:
    uv run scripts/extract_apk.py --list
    uv run scripts/extract_apk.py <slug_or_path>
    uv run scripts/extract_apk.py my_game --skip-jadx
    uv run scripts/extract_apk.py my_game --only raw
    uv run scripts/extract_apk.py my_game --force
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APKS_DIR = PROJECT_ROOT / "apks"
EXTRACTED_DIR = PROJECT_ROOT / "extracted"
GAMES_DIR = PROJECT_ROOT / "games"
TOOLS_DIR = PROJECT_ROOT / "tools"

SUPPORTED_EXTS = (".apk", ".xapk", ".apks")
ABI_SPLIT_RE = re.compile(r"config\.(arm64_v8a|armeabi_v7a|x86_64|x86)\.apk$", re.IGNORECASE)
NON_CONTENT_CONFIG_RE = re.compile(
    r"^config\.([a-z]{2}(_[A-Z]{2})?|[a-z]*dpi|tvdpi)\.apk$", re.IGNORECASE
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_zip_file(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            return f.read(4) == b"PK\x03\x04"
    except OSError:
        return False


def find_7z() -> Path:
    for candidate in (
        Path(r"C:\Program Files\7-Zip\7z.exe"),
        Path(r"C:\Program Files (x86)\7-Zip\7z.exe"),
    ):
        if candidate.exists():
            return candidate
    found = shutil.which("7z")
    if found:
        return Path(found)
    raise FileNotFoundError("7z.exe not found. Please install 7-Zip or add it to PATH.")


def tool_env() -> dict[str, str]:
    env = os.environ.copy()
    jdk_dir = TOOLS_DIR / "jdk"
    extra_paths = [
        jdk_dir / "bin",
        TOOLS_DIR / "apktool",
        TOOLS_DIR / "jadx" / "bin",
        TOOLS_DIR / "rg",
        Path(r"C:\Program Files\7-Zip"),
    ]
    if jdk_dir.exists():
        env["JAVA_HOME"] = str(jdk_dir)
    prefix = os.pathsep.join(str(p) for p in extra_paths if p.exists())
    env["PATH"] = f"{prefix}{os.pathsep}{env.get('PATH', '')}"
    return env


def run_cmd(cmd: list[str], env: dict[str, str]) -> None:
    print(f"[RUN] {' '.join(cmd)}")
    subprocess.run(cmd, env=env, check=True)


def list_packages() -> None:
    apks = sorted(
        p for p in APKS_DIR.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    extracted_set = {p.name for p in EXTRACTED_DIR.iterdir() if p.is_dir()} if EXTRACTED_DIR.exists() else set()
    games_set = {p.name for p in GAMES_DIR.iterdir() if p.is_dir()} if GAMES_DIR.exists() else set()

    print("=== apks/ <-> extracted/ <-> games/ mapping ===")
    if not apks:
        print("  (no .apk / .xapk / .apks files in apks/)")
    for apk in apks:
        slug = apk.stem
        out = EXTRACTED_DIR / slug
        parts = [sub for sub in ("bundle", "raw", "apktool", "jadx") if (out / sub).exists()]
        ext_status = f"extracted({','.join(parts)})" if parts else "not extracted"
        doc_status = "games/ OK" if slug in games_set else "no games/ doc"
        print(f"  {apk.name:<34} -> {slug:<22} [{ext_status}] [{doc_status}]")
        extracted_set.discard(slug)
        games_set.discard(slug)

    if extracted_set:
        print("\n=== extracted/ without matching file in apks/ ===")
        for slug in sorted(extracted_set):
            print(f"  extracted/{slug}/")

    if games_set:
        print("\n=== games/ docs without local file in apks/ ===")
        for slug in sorted(games_set):
            print(f"  games/{slug}/")


def resolve_package(target: str) -> Path:
    direct = Path(target)
    if direct.is_file():
        return direct.resolve()
    in_apks = APKS_DIR / target
    if in_apks.is_file():
        return in_apks.resolve()
    for ext in SUPPORTED_EXTS:
        cand = APKS_DIR / f"{target}{ext}"
        if cand.is_file():
            return cand.resolve()
    raise FileNotFoundError(
        f"Cannot find '{target}' in {APKS_DIR} (supported: {', '.join(SUPPORTED_EXTS)})."
    )


def unpack_bundle(pkg_path: Path, out_dir: Path, z7: Path, env: dict[str, str], force: bool) -> dict:
    """Unpack .xapk/.apks bundle and identify base APK, ABI splits, asset-pack APKs, and OBBs."""
    if pkg_path.suffix.lower() == ".apk":
        return {
            "is_bundle": False,
            "manifest": None,
            "base_apk": pkg_path,
            "extra_apks": [],
            "obb_files": [],
        }

    bundle_dir = out_dir / "bundle"
    if force and bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    bundle_dir.mkdir(parents=True, exist_ok=True)
    run_cmd([str(z7), "x", str(pkg_path), f"-o{bundle_dir}", "-y"], env)

    manifest = None
    manifest_path = bundle_dir / "manifest.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = None

    all_apks = sorted(bundle_dir.rglob("*.apk"), key=lambda p: p.stat().st_size, reverse=True)
    if not all_apks:
        raise RuntimeError(f"No .apk found inside bundle {pkg_path.name}")

    base_apk: Path | None = None
    if manifest and isinstance(manifest.get("split_apks"), list):
        for entry in manifest["split_apks"]:
            if entry.get("id") == "base" and entry.get("file"):
                cand = bundle_dir / entry["file"]
                if cand.is_file():
                    base_apk = cand
                    break
    if base_apk is None and manifest and manifest.get("package_name"):
        cand = bundle_dir / f"{manifest['package_name']}.apk"
        if cand.is_file():
            base_apk = cand
    if base_apk is None:
        for a in all_apks:
            if a.name.lower() == "base.apk":
                base_apk = a
                break
    if base_apk is None:
        non_config = [a for a in all_apks if not a.name.lower().startswith("config.")]
        base_apk = non_config[0] if non_config else all_apks[0]

    # Collect ABI splits and asset-pack APKs (skip pure language/dpi config splits)
    extra_apks: list[Path] = []
    for a in all_apks:
        if a == base_apk:
            continue
        if ABI_SPLIT_RE.search(a.name) or not NON_CONTENT_CONFIG_RE.match(a.name):
            extra_apks.append(a)

    obb_files = sorted(bundle_dir.rglob("*.obb"))
    return {
        "is_bundle": True,
        "manifest": manifest,
        "base_apk": base_apk,
        "extra_apks": extra_apks,
        "obb_files": obb_files,
    }


def detect_engine(raw_dir: Path) -> dict:
    so_files = {p.name.lower(): p for p in raw_dir.rglob("*.so")}
    all_rel = [str(p.relative_to(raw_dir)).replace("\\", "/") for p in raw_dir.rglob("*") if p.is_file()]
    rel_lower = [s.lower() for s in all_rel]

    abis = sorted(
        p.name for p in (raw_dir / "lib").iterdir() if p.is_dir()
    ) if (raw_dir / "lib").exists() else []

    engines: list[str] = []
    recommendations: list[str] = []

    if "libil2cpp.so" in so_files or any("global-metadata.dat" in s for s in rel_lower):
        engines.append("Unity (IL2CPP)")
        recommendations.append("tools/engines/unity/: Il2CppDumper + AssetStudio (or `uv add UnityPy`)")
    elif any(k.startswith("libmono") for k in so_files) or any("assets/bin/data/managed/" in s for s in rel_lower):
        engines.append("Unity (Mono)")
        recommendations.append("tools/engines/unity/: ILSpy + AssetStudio (or `uv add UnityPy`)")
    elif "libunity.so" in so_files:
        engines.append("Unity (Unknown scripting backend)")
        recommendations.append("tools/engines/unity/: AssetStudio (or `uv add UnityPy`)")

    if "libue4.so" in so_files or "libunreal.so" in so_files or any(s.endswith(".pak") for s in rel_lower):
        engines.append("Unreal Engine")
        recommendations.append("tools/engines/unreal/: FModel / umodel")

    if any("cocos" in k for k in so_files):
        engines.append("Cocos2d-x / Cocos Creator")
        recommendations.append("tools/engines/cocos/: inspect assets/src, assets/res, or JSC/Lua scripts")

    if "libgodot_android.so" in so_files:
        engines.append("Godot")
        recommendations.append("tools/engines/godot/: gdsdecomp")

    if "libflutter.so" in so_files:
        engines.append("Flutter")

    if "libreactnativejni.so" in so_files or any("index.android.bundle" in s for s in rel_lower):
        engines.append("React Native")

    if not engines:
        engines.append("Native Android (Java/Kotlin) or custom engine")

    sqlite_files = [s for s in all_rel if s.lower().endswith((".db", ".sqlite", ".sqlite3"))]

    return {
        "engines": engines,
        "abis": abis,
        "dex_count": sum(1 for s in rel_lower if s.endswith(".dex")),
        "so_count": len(so_files),
        "sqlite_files": sqlite_files[:20],
        "recommendations": recommendations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract APK/XAPK into extracted/<slug>/ with engine detection.")
    parser.add_argument("target", nargs="?", help="Package slug in apks/ (e.g. my_game or my_game.xapk) or file path")
    parser.add_argument("--list", action="store_true", help="List apks/, extracted/, and games/ mapping status")
    parser.add_argument("--only", choices=("raw", "apktool", "jadx"), help="Run only one extraction stage")
    parser.add_argument("--skip-jadx", action="store_true", help="Skip JADX decompilation (faster)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output subdirectories")
    args = parser.parse_args()

    if args.list:
        list_packages()
        return 0

    if not args.target:
        parser.print_help()
        return 1

    pkg_path = resolve_package(args.target)
    slug = pkg_path.stem
    out_dir = EXTRACTED_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    env = tool_env()
    z7 = find_7z()
    bundle_info = unpack_bundle(pkg_path, out_dir, z7, env, args.force)
    base_apk: Path = bundle_info["base_apk"]

    stages = [args.only] if args.only else (["raw", "apktool"] if args.skip_jadx else ["raw", "apktool", "jadx"])

    if "raw" in stages:
        raw_dir = out_dir / "raw"
        if args.force and raw_dir.exists():
            shutil.rmtree(raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)

        # Unpack base APK first, then overlay ABI splits & asset-pack APKs so lib/ and assets/ are unified
        run_cmd([str(z7), "x", str(base_apk), f"-o{raw_dir}", "-y"], env)
        for extra in bundle_info["extra_apks"]:
            run_cmd([str(z7), "x", str(extra), f"-o{raw_dir}", "-aoa", "-y"], env)

        info = detect_engine(raw_dir)
        manifest = bundle_info["manifest"] or {}
        info.update(
            {
                "slug": slug,
                "source_file": pkg_path.name,
                "source_sha256": sha256_file(pkg_path),
                "is_bundle": bundle_info["is_bundle"],
                "package_name": manifest.get("package_name"),
                "version_name": manifest.get("version_name"),
                "version_code": manifest.get("version_code"),
                "base_apk": base_apk.name,
                "base_apk_sha256": sha256_file(base_apk),
                "merged_split_apks": [p.name for p in bundle_info["extra_apks"]],
                "obb_files": [
                    {"file": p.name, "size_bytes": p.stat().st_size, "is_zip": is_zip_file(p)}
                    for p in bundle_info["obb_files"]
                ],
            }
        )
        (out_dir / "summary.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")

        print("\n=== Detected Engine / Summary ===")
        print(f"  Slug    : {slug}")
        print(f"  SHA-256 : {info['source_sha256']}")
        if info["package_name"]:
            print(f"  Package : {info['package_name']} ({info['version_name']} / {info['version_code']})")
        print(f"  Engines : {', '.join(info['engines'])}")
        print(f"  ABIs    : {', '.join(info['abis']) or 'none'}")
        print(f"  DEX/SO  : {info['dex_count']} dex, {info['so_count']} .so")
        if info["merged_split_apks"]:
            print(f"  Splits  : {', '.join(info['merged_split_apks'])}")
        if info["obb_files"]:
            obb_desc = ", ".join(f"{o['file']} ({'zip' if o['is_zip'] else 'raw'})" for o in info["obb_files"])
            print(f"  OBB     : {obb_desc}")
        if info["sqlite_files"]:
            print(f"  SQLite  : {len(info['sqlite_files'])} file(s), e.g. {info['sqlite_files'][0]}")
        for rec in info["recommendations"]:
            print(f"  Suggest : {rec}")
        print()

    if "apktool" in stages:
        apktool_dir = out_dir / "apktool"
        apktool_bat = TOOLS_DIR / "apktool" / "apktool.bat"
        cmd = [str(apktool_bat), "d", str(base_apk), "-o", str(apktool_dir)]
        if args.force:
            cmd.append("-f")
        run_cmd(cmd, env)

    if "jadx" in stages:
        jadx_dir = out_dir / "jadx"
        if args.force and jadx_dir.exists():
            shutil.rmtree(jadx_dir)
        jadx_bat = TOOLS_DIR / "jadx" / "bin" / "jadx.bat"
        cmd = [str(jadx_bat), "-d", str(jadx_dir), str(base_apk)]
        print(f"[RUN] {' '.join(cmd)}")
        res = subprocess.run(cmd, env=env)
        # JADX returns exit code 3 when decompilation completes with minor per-class errors
        if res.returncode not in (0, 3):
            raise subprocess.CalledProcessError(res.returncode, cmd)
        if res.returncode == 3:
            print("[WARN] JADX finished with partial class errors (exit code 3); output is usable.")

    print(f"\nDone! Extracted: {out_dir}")
    print(f"Research docs target: {GAMES_DIR / slug}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
