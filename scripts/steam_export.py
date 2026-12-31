#!/usr/bin/env python3
"""
Kova Veltrix — steam_export.py
Automates exporting a Godot 4 project for Steam distribution.

Usage:
    python scripts/steam_export.py --project /path/to/godot/project \
                                   --preset "Windows Desktop" \
                                   --output ./dist/windows \
                                   [--steam-app-id 480]

Requirements:
    - Godot 4 headless binary on PATH (or set GODOT4_BIN env var)
    - Export templates installed for the target platform
    - SteamSDK redistributable (optional, for steam_appid.txt injection)
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_godot_binary() -> str:
    env_bin = os.environ.get("GODOT4_BIN")
    if env_bin:
        return env_bin
    for name in ("godot4", "godot", "Godot_v4"):
        found = shutil.which(name)
        if found:
            return found
    sys.exit(
        "ERROR: Godot 4 binary not found.\n"
        "Set the GODOT4_BIN environment variable or add Godot to your PATH."
    )


def export(project: Path, preset: str, output: Path, headless: bool) -> int:
    output.mkdir(parents=True, exist_ok=True)
    godot = find_godot_binary()
    cmd = [
        godot,
        "--path", str(project),
        "--export-release", preset,
        str(output / "game"),
    ]
    if headless:
        cmd.insert(1, "--headless")

    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


def inject_steam_app_id(output: Path, app_id: int) -> None:
    id_file = output / "steam_appid.txt"
    id_file.write_text(str(app_id))
    print(f"Wrote {id_file} with App ID {app_id}")


def copy_steam_sdk(output: Path, sdk_path: Path, platform: str) -> None:
    """Copy the correct Steam redistributable DLL/SO into the export folder."""
    redist_map = {
        "windows": sdk_path / "redistributable_bin" / "win64" / "steam_api64.dll",
        "linux":   sdk_path / "redistributable_bin" / "linux64" / "libsteam_api.so",
        "macos":   sdk_path / "redistributable_bin" / "osx" / "libsteam_api.dylib",
    }
    src = redist_map.get(platform.lower())
    if src is None:
        print(f"WARNING: Unknown platform '{platform}' — skipping SDK copy.")
        return
    if not src.exists():
        print(f"WARNING: SDK file not found at {src} — skipping.")
        return
    dest = output / src.name
    shutil.copy2(src, dest)
    print(f"Copied {src.name} → {dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export a Godot 4 project for Steam.")
    parser.add_argument("--project",  required=True, help="Path to the Godot project directory.")
    parser.add_argument("--preset",   required=True, help="Export preset name (must exist in export_presets.cfg).")
    parser.add_argument("--output",   required=True, help="Output directory for the exported build.")
    parser.add_argument("--steam-app-id", type=int, default=0, help="Steam App ID (0 to skip).")
    parser.add_argument("--sdk-path", default="", help="Path to Steamworks SDK root (optional).")
    parser.add_argument("--platform", default="windows", choices=["windows", "linux", "macos"],
                        help="Target platform for SDK copy.")
    parser.add_argument("--no-headless", action="store_true", help="Don't pass --headless to Godot.")
    args = parser.parse_args()

    project = Path(args.project).resolve()
    output  = Path(args.output).resolve()

    if not project.exists():
        sys.exit(f"ERROR: Project path does not exist: {project}")

    print(f"=== Kova Veltrix Steam Export ===")
    print(f"  Project : {project}")
    print(f"  Preset  : {args.preset}")
    print(f"  Output  : {output}")
    print()

    code = export(project, args.preset, output, headless=not args.no_headless)
    if code != 0:
        sys.exit(f"ERROR: Godot export failed with exit code {code}.")

    if args.steam_app_id:
        inject_steam_app_id(output, args.steam_app_id)

    if args.sdk_path:
        copy_steam_sdk(output, Path(args.sdk_path), args.platform)

    print("\n✓ Export complete.")


if __name__ == "__main__":
    main()
