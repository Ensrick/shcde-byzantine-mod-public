"""A --python pre-script: the Magpie on the sword props of the open Vanguard_Actions.blend (magpie.install),
for any Vanguard render script that runs after it, e.g. the sword thrust review:

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/use_magpie.py --python art/vanguard/render_melee_b3.py -- sword_thrust
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import magpie  # noqa: E402

print("## magpie on", magpie.install())
