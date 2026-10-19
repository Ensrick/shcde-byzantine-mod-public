import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
S=R/'_work/varangian/axe_ladder_climb_r2'
M=Path('C:/CodexArtReviews/byzantine-varangian-axe-climb-r2')
SOURCE=R/'_work/varangian/axe_ladder_climb_r1/candidate.blend'
SOURCE_SHA='4bdc8c50de4ee5d5a3df3636e210d4a3b79e35d91621f921316fb330778da696'
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def record(name,value):
    S.mkdir(parents=True,exist_ok=True);(S/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
