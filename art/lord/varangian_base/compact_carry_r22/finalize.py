"""Freeze selected evidence and compose actual-render review media."""
import json, hashlib, shutil
from pathlib import Path
from PIL import Image, ImageDraw
own=Path(__file__).resolve().parent
root=Path('C:/CodexArtBackups/lord-varangian/compact_carry_r22')
audit=json.loads((root/'audit_v4/audit.json').read_text())
assert audit['raw_scope_preserved'] and audit['native_limits_rest_fists_preserved']
dest=Path('C:/Users/danjo/Downloads/Lord_Compact_Carry_R22');dest.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1440,560),(38,38,38));draw=ImageDraw.Draw(sheet)
for i,n in enumerate(['front','quarter','side']):
 p=root/'review_v1'/('whole_'+n+'.png');im=Image.open(p).convert('RGB');im.thumbnail((480,534));sheet.paste(im,(i*480+(480-im.width)//2,24));draw.text((i*480+12,6),n.title(),fill='white')
 shutil.copy2(p,dest/p.name)
for n in ['diagnostic_front','diagnostic_side','diagnostic_other_side']:
 shutil.copy2(root/'review_v1'/(n+'.png'),dest/(n+'.png'))
sheet.save(dest/'carry_three_angles.png')
for p in own.glob('*.py'):p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=dict(status='PROPOSED static model/pose; author review pending',source=audit['source'],source_sha256=audit['source_sha256'],candidate=audit['candidate'],candidate_sha256=audit['candidate_sha256'],audit=audit,review_folder=str(dest),recipes={p.name:sha(p) for p in own.glob('*.py')},visual_inspection=dict(reviewer='Sol, self-review',views=['fitted_v3 front/side/other_side','review_v1 full front/quarter/side','review_v1 diagnostic front/side/other_side'],observations=['Both elbows are bent; right elbow is lower and nearer his side, left elbow nearer left side; mace closer to chest.','Sleeve narrowing is modest. Existing underarmor intersections and hand/forearm seams remain visible.','No claim of complete walk, cloth update or in-game correction.']),installation='Not exported or installed')
(own/'PROPOSED_REVIEW.json').write_text(json.dumps(report,indent=2)+'\n')
shutil.copy2(own/'PROPOSED_REVIEW.json',dest/'Review.json')
print('Packaged',dest,'actual saved grips',audit['actual_saved_grips'],'fist errors',audit['actual_fist_rigid_error_mm'])
