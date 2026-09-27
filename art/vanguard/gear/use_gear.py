"""A --python pre-script: all the Vanguard's gear on the open file (vanguard_gear.install), for any Vanguard
render script that runs after it. The team colour is "sample" (palette 1, the reviews) unless the environment
variable VANGUARD_TEAM is "neutral" (the atlas's colour pass).

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/use_gear.py --python art/vanguard/render_core.py -- idle
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vanguard_gear  # noqa: E402

print("## vanguard gear", vanguard_gear.install(os.environ.get("VANGUARD_TEAM", "sample")))
