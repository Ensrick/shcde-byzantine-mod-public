"""The Vanguard's shared motions on the Bedouin Skirmisher carrier (hoplite-actions, art/shared_motions/: 3880c73 dig
and fill, 0ef8c4a ladder climb and fall), in his kit on his outfit, for render_unit_sprites.py. See
unit_shared_motions.py for how each frame is made; the blocks render into the same raw folder as unit_vanguard.py's
(runtime/preview/out/vanguard/raw), and both build one body_skirmisher atlas.
  dig           768-887 (15 phases; fill plays it backwards)
  ladder_climb  888-983 (12 phases, one rung)
  ladder_fall   2364-2427 (8 phases; each group of 8 slots holds the facings turned by four)
"""
import unit_shared_motions as shared

REPO = shared.REPO
BLEND = REPO / "art" / "outfits" / "outfit_vanguard.blend"
UNIT = "Vanguard"
FILE = "body_skirmisher"
MAX_SLOT = 2427              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
INPUTS = ("art/outfits/outfit_vanguard.blend",) + shared.UNIT_INPUTS["vanguard"] + shared.COMMON_INPUTS
BLOCKS = shared.BLOCKS
SHADOW_EXCLUDE = ()         # every rendered part casts its shadow (the guide ladder is hidden)


def frames(block):
    return shared.frames("vanguard", block)


class Posing(shared.Posing):
    def __init__(self):
        super().__init__("vanguard")

