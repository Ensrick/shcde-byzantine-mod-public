"""Private Cataphract mount candidate, rendered beside the production atlas.

Set the mount before the base module builds its Stage.  Keeping a separate
unit/out folder preserves the current Cataphract atlas and its four coats.
"""

import os

from unit_cataphract import *  # noqa: F401,F403
from unit_cataphract import INPUTS as BASE_INPUTS, Posing as BasePosing, frames as base_frames


UNIT = "CataphractKenchoo"
# options (cataphract-helper, 2026-09-27; art/cataphract/lamellar/README.md, "Changes"): the barding kept outside the
# Kenchoo body (art/cataphract/b3/kenchoo_barding.py)
KENCHOO_BARDING_ROOM = True
INPUTS = BASE_INPUTS + (
    "art/cataphract/b3/cat_horse.py",
    "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend",
) + (("art/cataphract/b3/kenchoo_barding.py",) if KENCHOO_BARDING_ROOM else ())
_frozen_inputs = None


def frames(block):
    # render_identity_sprites requests this once per block, before making any
    # geometry or beauty frames.  A concurrent edit must not mix into an atlas.
    import cat_horse
    if _frozen_inputs is None:
        raise RuntimeError("Kenchoo source guard was not initialized")
    cat_horse.verify_inputs(_frozen_inputs)
    return base_frames(block)


class Posing(BasePosing):
    def __init__(self):
        global _frozen_inputs
        os.environ["CAT_HORSE"] = "kenchoo"
        import importlib
        import sys
        sys.path.insert(0, str(B3))
        sys.path.insert(0, str(B3 / "melee"))
        sys.path.insert(0, str(B3 / "deaths"))
        import cat_horse
        cat_horse.check_state_sources()
        _frozen_inputs = cat_horse.freeze_inputs(INPUTS)
        cc = cat_horse.frozen_common()
        cat_horse.install(cc)
        if KENCHOO_BARDING_ROOM:
            import kenchoo_barding
            kenchoo_barding.install(cc)
        for name in ("cat_idle", "cat_celebrate", "cat_melee", "cat_deaths"):
            importlib.import_module(name)
        super().__init__()
