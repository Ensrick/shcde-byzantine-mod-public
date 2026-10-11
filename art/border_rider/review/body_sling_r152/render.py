"""Full stationary actions with the same view directions and sprite lighting."""
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
source=R/'art/border_rider/review/right_shoulder_carry_r150/render_g.py';code=source.read_text()
for old,new in {'fitting_manifest_g.json':'fitting_manifest.json','saved_audit_g.json':'saved_audit.json','R150_Right_Carry_Review':'R152_Body_Sling_Review','_work/native_g':'_work/native','render_manifest_g.json':'render_manifest.json','## R150':'## R152','r150-native-complete-shots/1':'r152-native-complete-shots/1','(0,-.2,1.55)':'(0,-.2,1.83)','camera_scale\':4.1':'camera_scale\':4.4','target\':[0,-.2,1.55]':'target\':[0,-.2,1.83]','Vector(direction),4.1':'Vector(direction),4.4'}.items():
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(source),'exec'))
