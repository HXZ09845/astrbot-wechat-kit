#!/usr/bin/env python3
"""
Safely install the Volcengine Doubao TTS V3 (seed-tts-2.0) adapter patch
into a local AstrBot Python environment.

Usage:
    python3 patches/apply_volcengine_v3_patch.py
    python3 patches/apply_volcengine_v3_patch.py --python ~/.local/share/uv/tools/astrbot/bin/python
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

PATCH_SRC = Path(__file__).resolve().parent / "volcengine_tts_v3.py"


def find_target(python_bin: str) -> Path:
    cmd = [
        python_bin,
        "-c",
        "import astrbot.core.provider.sources.volcengine_tts as m; print(m.__file__)",
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return Path(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply Volcengine TTS V3 patch to AstrBot")
    parser.add_argument(
        "--python",
        default=str(Path.home() / ".local/share/uv/tools/astrbot/bin/python"),
        help="Path to the Python executable inside AstrBot's environment",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print target path without modifying files")
    args = parser.parse_args()

    python_bin = args.python
    if not Path(python_bin).exists():
        python_bin = sys.executable

    target = find_target(python_bin)
    print(f"Found AstrBot volcengine_tts.py at: {target}")

    if args.dry_run:
        print("[dry-run] No files modified.")
        return

    backup = target.with_suffix(".py.bak")
    if not backup.exists():
        shutil.copy2(target, backup)
        print(f"Backed up original file to: {backup}")

    shutil.copy2(PATCH_SRC, target)
    print("Applied Volcengine TTS V3 patch successfully. Restart AstrBot to take effect.")


if __name__ == "__main__":
    main()
