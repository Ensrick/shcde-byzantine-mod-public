"""Private visual preflight in parallel with native audits; no author verdict."""
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
source=R/'art/border_rider/review/right_shoulder_carry_r150/render_g.py';code=source.read_text()
start=code.index("audit=json.loads((O/'saved_audit_g.json').read_bytes())");end=code.index('cfg=json.loads',start);gate=code[start:end];assert "assert all(r['pass']" in gate and "candidate_sha256" in gate
code=code[:start]+code[end:]
changes={"fitting_manifest_g.json":"fitting_manifest.json","R150_Right_Carry_Review":"R151_Flank_Anchor_Review","_work/native_g":"_work/native","render_manifest_g.json":"render_manifest_preflight.json","## R150":"## R151 PRIVATE","r150-native-complete-shots/1":"r151-private-native-preflight/1"}
for old,new in changes.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(source),'exec'))
