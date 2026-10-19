"""Owned paths; editable sources are separate from disposable review media."""
import hashlib
import json
from pathlib import Path

R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
S = R / '_work/varangian/axe_ladder_climb_r1'
M = Path('C:/CodexArtReviews/byzantine-varangian-axe-climb-r1')
SOURCE = R / 'art/varangian/review/sword_climb_cloak_fit_r1/r25/Varangian_Sword_Climb_Fitted_Cloak_R25.blend'
SOURCE_SHA = '8052b68d13b91d7fc0a7ea13d27dfcc733c557531d4cbf01d036d8f6681ca8a8'
AXE = R / 'art/varangian/gear/_source/prepared/hand_axe.blend'
AXE_SHA = '58062fb4c3d8289097ac8614de3a7e478dd27737a3d076d5fd148a85f0a52329'

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def record(name, data):
    S.mkdir(parents=True, exist_ok=True)
    (S/name).write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
