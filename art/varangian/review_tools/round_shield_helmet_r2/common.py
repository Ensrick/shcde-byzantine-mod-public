from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
VAR = ROOT/'art/varangian'
WORK = ROOT/'_work/varangian/round_shield_helmet_r2'
MEDIA = Path('C:/CodexArtReviews/byzantine-varangian-petal-shield-r2')
R1 = HERE.parent/'shield_and_gilded_r1'
SOURCE = WORK.parent/'danish_melee_early_ragdoll_r4/candidate.blend'
SOURCE_HASH = 'd61d2e929e2d3bb8c751b30acabd92ab6e2d05a6a4f1c97f951522b01f8f5ce9'
SHIELD = 'Varangian_Core_danish_axe_Shield'
PAINT = 'Composite_Only_Petal_Paint_danish_axe'
PATTERNS = {'petals':'Petal wheel', 'chi_rho':'Chi-Rho', 'crescent':'Crescent and star',
            'four_discs':'Four-disc cross', 'diamond':'Diamond ring'}
COLORS = {'red':(106,19,26), 'blue':(20,67,103), 'neutral':(110,110,110)}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def save(name,value):
    with (WORK/name).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2)
        stream.write('\n')
