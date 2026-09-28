"""The Icon Bearer with his banner posed per frame, for render_identity_sprites.py: unit_icon_bearer's blocks, frames and
posing (runtime/preview/tools, carrier-measure's, imported read only), and after each frame's pose the banner's cloth
shaped from the frame's lattice nodes in the data ("banner_nodes_icon_space", ib_banner.py) with ib_common's
pose_banner. The banner's field is team colour (IB_Banner_Team carries team_colour), so the mask pass marks it; its
emblem (IB_Banner_Gold) is not. The banner is left out of the ground shadow, as the pole is.

For the team-colour test only (team_colour_test.ps1, this folder): the atlas's own module is unit_icon_bearer.py,
which poses the banner the same way once carrier-measure adds the call (README.md, "The banner"). As that module does,
this reads the data and ib_common as committed (UNIT_ICON_BEARER_REV, or HEAD). render_banner_frames.py puts this
folder on the path, so `--unit icon_bearer_banner` finds this module.
"""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
for p in (str(REPO / "runtime" / "preview" / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import unit_icon_bearer as base  # noqa: E402

UNIT, FILE, BLEND, MAX_SLOT = base.UNIT, base.FILE, base.BLEND, base.MAX_SLOT
INPUTS = base.INPUTS + ("art/icon_bearer/banner/unit_icon_bearer_banner.py",)
BLOCKS, FACINGS, STATES, DEATH_BASE = base.BLOCKS, base.FACINGS, base.STATES, base.DEATH_BASE
SHADOW_EXCLUDE = base.SHADOW_EXCLUDE + ("IB_Banner",)
frames = base.frames


class Posing(base.Posing):
    def __init__(self):
        super().__init__()
        self.ib = sys.modules["ib_common"]              # the committed ib_common, as base.Posing loaded it
        for s, d in self.data.items():
            missing = [n for n, a in d["actions"].items() if not a.get("banner_nodes_icon_space")]
            if missing:
                raise SystemExit(f"{s}: no banner nodes in {missing}: the data predates the banner")

    def pose(self, block, phase, alt):
        super().pose(block, phase, alt)
        _name, a, i = self.action(block, phase, alt)
        self.ib.pose_banner(self.icon, self.ib.banner_row(a, i))
        bpy.context.view_layer.update()
