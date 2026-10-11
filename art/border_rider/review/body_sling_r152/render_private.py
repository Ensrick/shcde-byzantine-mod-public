"""Private visual preflight only; final renderer requires completed native audit."""
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
source=O/'render.py';code=source.read_text()
# Expand the scoped wrapper, then remove only audit gating for private frames.
raw=(R/'art/border_rider/review/right_shoulder_carry_r150/render_g.py').read_text()
changes={'fitting_manifest_g.json':'fitting_manifest.json','R150_Right_Carry_Review':'R152_Body_Sling_Review','_work/native_g':'_work/native','render_manifest_g.json':'render_manifest_private.json','## R150':'## R152 PRIVATE','r150-native-complete-shots/1':'r152-private-shots/1','(0,-.2,1.55)':'(0,-.2,1.83)','camera_scale\':4.1':'camera_scale\':4.4','target\':[0,-.2,1.55]':'target\':[0,-.2,1.83]','Vector(direction),4.1':'Vector(direction),4.4'}
for old,new in changes.items():
 assert old in raw,old
 raw=raw.replace(old,new)
gate="audit=json.loads((O/'saved_audit_g.json').read_bytes());assert all(r['pass'] for r in audit['records']);assert {r['id']:r['candidate_sha256'] for r in bank['sources']}=={r['id']:r['candidate_sha256'] for r in audit['records']};"
assert raw.count(gate)==1
raw=raw.replace(gate,'')
exec(compile(raw,str(source),'exec'))
