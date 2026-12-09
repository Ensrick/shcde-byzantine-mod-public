import hashlib
import json
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[3]
WORK = ROOT / '_work/varangian/danish_held_climb_r3'
MEDIA = Path('C:/CodexArtReviews/byzantine-varangian-danish-held-climb-r3')
REVIEWS = ROOT / 'art/varangian/review'
BASE = REVIEWS / 'danish_ladder_climb_r2'
SOURCE = BASE / 'Varangian_Danish_Ladder_Climb_R2.blend'
STANCE = REVIEWS / 'danish_cloak_deep_red_r1/Varangian_Deep_Red_Cloak_R1.blend'
CANDIDATE = WORK / 'candidate.blend'
SOURCE_HASH = '39b8a70c059a34de50b67a096527c17ea95d651fa0e519d64ebbc9447a572c80'
STANCE_HASH = 'f4a0a2b789a52bb5a3f0d81d1bd846fe3d15f26f39cb0b4e0a7b9a597b337631'
RIG = 'Shared_Humanoid_CC0_Rig'
AXE = 'Varangian_Core_danish_axe_Weapon'
TURN = 'Shared_Humanoid_Height'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(name, value):
    with (WORK / name).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
