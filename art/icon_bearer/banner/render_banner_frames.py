"""Run runtime/preview/tools/render_identity_sprites.py (read only) with this folder on the path, so that
--unit icon_bearer_banner finds unit_icon_bearer_banner.py here. Everything after `--` goes to the renderer, e.g.:

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python art/icon_bearer/banner/render_banner_frames.py -- --unit icon_bearer_banner \
      --out art/icon_bearer/_work/banner_tc --blocks idle --keys idle_p01_f3

The output folder is art/icon_bearer's git-ignored _work/, never runtime/preview/out/.
"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
runpy.run_path(str(REPO / "runtime" / "preview" / "tools" / "render_identity_sprites.py"), run_name="__main__")
