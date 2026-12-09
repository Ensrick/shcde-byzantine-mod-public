import hashlib
import json
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[3]
WORK = ROOT / '_work/varangian/danish_melee_held_recoil_r3'
MEDIA = Path('C:/CodexArtReviews/byzantine-varangian-danish-melee-held-recoil-r3')
REVIEWS = ROOT / 'art/varangian/review'
BASE = REVIEWS / 'danish_melee_blood_r1'
FALL = REVIEWS / 'danish_forward_death_r4'
SOURCE = WORK.parent / 'danish_melee_soft_arms_r2/candidate.blend'
SOURCE_HASH = '2ccd3cebbe71b7b950eeb3f9f2522b6553c86f88ecfd109aa27e94ab6c9e5436'
CAMERA_SOURCE_HASH = '96f7030ab52befdca9b780ec91552582d823d4c11a314735fe84b56b27a69d60'
JOIN_FRAME = 24
CANDIDATE = WORK / 'candidate.blend'
RIG = 'Shared_Humanoid_CC0_Rig'
AXE = 'Varangian_Core_danish_axe_Weapon'
TURN = 'Shared_Humanoid_Height'


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(name, value):
    with (WORK / name).open('x', encoding='utf-8') as output:
        json.dump(value, output, indent=2)
        output.write('\n')
