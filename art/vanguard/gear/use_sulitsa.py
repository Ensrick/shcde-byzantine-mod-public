"""A --python pre-script: the sulitsa on every javelin prop of the open Vanguard_Actions.blend
(sulitsa.install), for any Vanguard render script that runs after it, e.g. the idle review:

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/use_sulitsa.py --python art/vanguard/render_core.py -- idle
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sulitsa  # noqa: E402

print("## sulitsa on", sulitsa.install())
