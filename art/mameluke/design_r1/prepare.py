"""Copy exact local donor snapshots; fail if their pinned versions changed."""
from pathlib import Path
import hashlib,json,shutil
HERE=Path(__file__).resolve().parent;R=HERE.parents[2];MAIN=R.parent/'shcde-byzantine-mod';SRC=HERE/'_source';SRC.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
donor=MAIN/'art/cataphract/review/shield_sentinel_round_r26/_work/cataphract_sentinel_round_crescent_star_r26.blend'
expected='62053317d75e1c96a8edbc85f112ce3745dcb279cecb3e86a3c745b929b42ea4'
target=SRC/'cataphract_frozen.blend'
if not target.exists():
 assert sha(donor)==expected,'Donor changed; locate the recorded checkpoint rather than silently using another version.'
 shutil.copy2(donor,target)
assert sha(target)==expected
helmet=MAIN/'art/mameluke/seljuk_helmet_review_r3/_source';out=SRC/'seljuk'
if not out.exists():shutil.copytree(helmet,out)
assert (out/'helmet.fbx').exists()
inputs={'cataphract_scene':{'source':str(donor),'local':str(target),'sha256':sha(target)},'helmet_files':[{'path':str(p.relative_to(SRC)),'sha256':sha(p)} for p in sorted(out.rglob('*')) if p.is_file()], 'reference_image':{'path':'C:/Users/danjo/Downloads/06f6e8c59233621b48438a57217ca8c3.jpg'},'copied_from_repository':str(MAIN)}
record=HERE/'source_receipt.json'
if record.exists():
 old=json.loads(record.read_text());assert old['cataphract_scene']['sha256']==inputs['cataphract_scene']['sha256'];assert old['helmet_files']==inputs['helmet_files'],'Frozen helmet files changed.'
record.write_text(json.dumps(inputs,indent=2));print('Pinned Cataphract and helmet are prepared; no source modification.')
