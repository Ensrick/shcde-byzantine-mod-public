import hashlib
import json
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[3]
WORK = ROOT / '_work/varangian/danish_melee_soft_arms_r2'
MEDIA = Path('C:/CodexArtReviews/byzantine-varangian-danish-melee-soft-arms-r2')
REVIEWS = ROOT / 'art/varangian/review'
BASE = REVIEWS / 'danish_melee_blood_r1'
FALL = REVIEWS / 'danish_forward_death_r4'
SOURCE = BASE / 'Varangian_Danish_Melee_Death_Blood_R1.blend'
SOURCE_HASH = '96f7030ab52befdca9b780ec91552582d823d4c11a314735fe84b56b27a69d60'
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
