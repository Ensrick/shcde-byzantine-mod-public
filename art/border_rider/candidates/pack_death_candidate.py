"""Pack the isolated death polish against untouched approved carrier frames.

This copies the approved 2,848-slot source set into ignored scratch, overlays
only the two candidate death blocks, then runs the existing exact slot,
silhouette, pivot, and atlas pixel round-trip checks. It never writes to the
approved private frames, staged carrier, or game install.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import pack_private_atlas as packer  # noqa: E402

ROOT = HERE / "_work" / "death_polish"
BASE = HERE / "_work" / "private_frames"
CANDIDATE = ROOT / "private_frames"
PACK_INPUT = ROOT / "pack_input"
PACK_OUTPUT = ROOT / "private_atlas"


def main():
    assert BASE.is_dir() and CANDIDATE.is_dir()
    for mode in ("death", "death_arrow"):
        for suffix in ("", "_mask"):
            assert (CANDIDATE / f"{mode}{suffix}.json").is_file(), mode + suffix
    shutil.copytree(BASE, PACK_INPUT, dirs_exist_ok=True)
    shutil.copytree(CANDIDATE, PACK_INPUT, dirs_exist_ok=True)
    packer.RAW = PACK_INPUT
    packer.OUT = PACK_OUTPUT
    packer.main()
    print(f"PASS: isolated complete atlas round-trip at {PACK_OUTPUT}")


if __name__ == "__main__":
    main()
