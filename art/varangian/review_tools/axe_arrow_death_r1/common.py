import hashlib, json
from pathlib import Path
R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
O = R / 'art/varangian/review/axe_arrow_death_r1'
BASE = R / 'art/varangian/review/axe_weighted_death_r1/fitted_final_candidate.blend'
SOURCE = R / 'art/varangian/review/sword_arrow_clearance_r3/r5/Varangian_Sword_Arrow_Clearance_R5.blend'
RIG = 'Shared_Humanoid_CC0_Rig'
TURN = 'Shared_Humanoid_Height'
AXE = 'Varangian_Core_one_hand_axe_Weapon'
BOARD = 'Varangian_Core_sword_shield_Shield'
CAPE = 'Joined melee cloak | Native sewn panels'
ARROWS = ['Overnight arrow shaft', 'Overnight arrow fletching']

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def read(name):
    return json.loads((O / name).read_text())

def write(name, value):
    (O / name).write_text(json.dumps(value, indent=2) + '\n')

def mat(matrix):
    return [list(row) for row in matrix]

def error(a, b):
    return max(abs(x - y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))

def require_sources():
    for name, digest in json.loads((H / 'SOURCES.json').read_text())['files'].items():
        assert sha(R / name) == digest, name
