"""Trial (not adopted): a deeper trousers safety net (Shrinkwrap project limit 40 mm -> limit=<m>).

  blender --background -t 2 --factory-startup --python-exit-code 1 <BASE .blend> \
      --python <this folder>/trials/deep_net.py -- --tag deep_net_90 --install limit=0.09

Sets skirt_rig.PROJECT_LIMIT before evaluate.py installs the rig, then runs evaluate.py unchanged
(writes out/eval_<tag>.json). Result in README.md.
"""

import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import skirt_rig as sr  # noqa: E402

sr.PROJECT_LIMIT = float(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("limit=")), "0.09"))
sys.argv = [a for a in sys.argv if not a.startswith("limit=")]
runpy.run_path(str(HERE / "evaluate.py"), run_name="__main__")
