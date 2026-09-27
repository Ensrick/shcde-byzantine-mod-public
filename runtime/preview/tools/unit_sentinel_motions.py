"""The Sentinel's shared motions on the Archer carrier (hoplite-actions, art/shared_motions/: 16c6a8f dig and fill,
566754d ladder climb and fall), in his kit on his outfit, for render_unit_sprites.py. See unit_shared_motions.py for how
each frame is made; the blocks render into the same raw folder as unit_sentinel.py's (runtime/preview/out/sentinel/raw),
and both build one body_archer atlas. The shared fall takes the place of Sol's (unit_sentinel.py's "fall"), so the
fall follows the shared climb in the same kit.
  ladder_climb  888-983 (12 phases, one rung)
  ladder_fall   984-1047 (8 phases, the facings turned by four)
  dig           1048-1175 (16 phases; fill plays it backwards)
"""
import unit_shared_motions as shared

REPO = shared.REPO
BLEND = REPO / "art" / "outfits" / "outfit_sentinel.blend"
UNIT = "Sentinel"
FILE = "body_archer"
MAX_SLOT = 1751              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
INPUTS = ("art/outfits/outfit_sentinel.blend",) + shared.UNIT_INPUTS["sentinel"] + shared.COMMON_INPUTS
BLOCKS = shared.BLOCKS
SHADOW_EXCLUDE = ()         # every rendered part casts its shadow (the guide ladder is hidden)


def frames(block):
    return shared.frames("sentinel", block)


class Posing(shared.Posing):
    def __init__(self):
        super().__init__("sentinel")

