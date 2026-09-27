"""Run runtime/preview/tools/render_identity_sprites.py (read only) with this folder on the path, so that
--unit cataphract_cloak finds unit_cataphract_cloak.py here. Everything after `--` goes to the renderer, e.g.:

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python art/cataphract/b3/cloak/render_cloak_frames.py -- --unit cataphract_cloak \
      --out art/cataphract/b3/cloak/_work/cloak --blocks walk_A --keys walk_A_p00_f7

The output folder is this folder's git-ignored _work/, never runtime/preview/out/.
"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE))
runpy.run_path(str(REPO / "runtime" / "preview" / "tools" / "render_identity_sprites.py"), run_name="__main__")
