"""Run the shared renderer with its optional helmet material override.

The override lives in render_sprites.py so all action wrappers can use the
same setting. The approved .blend is opened but never saved.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPRITES = HERE.parents[1]
sys.path.insert(0, str(SPRITES))
import render_sprites as renderer  # noqa: E402


if __name__ == "__main__":
    renderer.main()
