import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
S=R/'_work/varangian/axe_walk_roll_reverse_r3'
M=Path('C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r3')
SOURCE=R/'_work/varangian/axe_walk_head_forward_r2/candidate.blend'
SOURCE_SHA='de061f2c15b6efd6b511e57161a008ce1186662922c30c9f55a02d9e4a9f3a29'
WEAPON='Varangian_SharedRest_OneHand_Axe';RIG='Shared_Humanoid_CC0_Rig'
OLD=R/'art/varangian/review_tools/axe_walk_fit_r1'
PREVIOUS=R/'art/varangian/review_tools/axe_walk_head_forward_r2'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(name,value):
    S.mkdir(parents=True,exist_ok=True);(S/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
