import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
S=R/'_work/varangian/axe_walk_fit_r1'
M=Path('C:/CodexArtReviews/byzantine-varangian-axe-walk-fit-r1')
WALK=R/'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_axe.blend'
GUARD=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(name,value):
    S.mkdir(parents=True,exist_ok=True);(S/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
