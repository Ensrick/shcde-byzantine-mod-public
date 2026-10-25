import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
S=R/'_work/varangian/axe_walk_head_forward_r2'
M=Path('C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1/current_r2')
SOURCE=R/'_work/varangian/axe_walk_fit_r1/candidate_e.blend'
SOURCE_SHA='0d84d87d27a5a3cc5b9f9f41bccc8205d349db7fd05c46b603e687932df58fa0'
WEAPON='Varangian_SharedRest_OneHand_Axe';RIG='Shared_Humanoid_CC0_Rig'
OLD=R/'art/varangian/review_tools/axe_walk_fit_r1'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(name,value):
    S.mkdir(parents=True,exist_ok=True);(S/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
