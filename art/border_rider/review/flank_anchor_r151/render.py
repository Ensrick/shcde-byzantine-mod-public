"""Full untouched-material native three-camera source reviews."""
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
original=R/'art/border_rider/review/right_shoulder_carry_r150/render_g.py'
code=original.read_text()
changes={"fitting_manifest_g.json":"fitting_manifest.json","saved_audit_g.json":"saved_audit.json","R150_Right_Carry_Review":"R151_Flank_Anchor_Review","_work/native_g":"_work/native","render_manifest_g.json":"render_manifest.json","## R150":"## R151","r150-native-complete-shots/1":"r151-native-complete-shots/1"}
for old,new in changes.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(original),'exec'))
