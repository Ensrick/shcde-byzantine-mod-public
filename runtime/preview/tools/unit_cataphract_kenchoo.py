"""Private Cataphract mount candidate, rendered beside the production atlas.

Set the mount before the base module builds its Stage.  Keeping a separate
unit/out folder preserves the current Cataphract atlas and its four coats.
"""

import os

from unit_cataphract import *  # noqa: F401,F403
from unit_cataphract import INPUTS as BASE_INPUTS, Posing as BasePosing, frames as base_frames


UNIT = "CataphractKenchoo"
# options (cataphract-helper, 2026-09-27; art/cataphract/lamellar/README.md, "Changes"): the barding kept outside the
# Kenchoo body (art/cataphract/b3/kenchoo_barding.py); the team cloak and the long teardrop shield on every frame
# (art/cataphract/b3/cloak/), their cloth cached in CLOTH_CACHE for every pass (the beauty, the coats, the gold IDs)
KENCHOO_BARDING_ROOM = True
CLOAK_AND_SHIELD = True
CLOTH_CACHE = REPO / "runtime" / "preview" / "out" / "cataphract_kenchoo" / "cloth_cache"
INPUTS = BASE_INPUTS + (
    "art/cataphract/b3/cat_horse.py",
    "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend",
) + (("art/cataphract/b3/kenchoo_barding.py",) if KENCHOO_BARDING_ROOM else ()) + (
    ("art/cataphract/b3/cloak/cat_cloak.py", "art/cataphract/b3/cloak/cat_shield.py",
     "art/cataphract/b3/cloak/unit_cataphract_cloak.py",
     "art/cataphract/b3/gear/_source/prepared/shield.blend") if CLOAK_AND_SHIELD else ())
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


if CLOAK_AND_SHIELD and bpy is not None:     # (system Python, the packer, reads only the plan above)
    import hashlib
    import json
    import sys as _sys
    _sys.path.insert(0, str(B3 / "cloak"))
    from unit_cataphract_cloak import CloakShield as _CloakShield
    _KenchooPosing = Posing

    class Posing(_CloakShield, _KenchooPosing):
        """The Kenchoo candidate with the team cloak and the teardrop shield (unit_cataphract_cloak.CloakShield),
        each group's cloth read from CLOTH_CACHE when an earlier pass made it from these same inputs."""
        cloth_cache = CLOTH_CACHE

        def __init__(self):
            super().__init__()
            self.fingerprint = hashlib.sha256(json.dumps(_frozen_inputs, sort_keys=True).encode()).hexdigest()
