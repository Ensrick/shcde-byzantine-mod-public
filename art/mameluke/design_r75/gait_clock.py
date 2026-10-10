"""Actual native source RED/GREEN clock mapping; no fitted or rewritten poses."""
from pathlib import Path
import json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');I=json.loads((H/'intake.json').read_text());bpy.ops.wm.open_mainfile(filepath=I['sources']['approved_idle']['scene']);s=bpy.context.scene;horse=bpy.data.objects['AnimalArmature'];reference=Path('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz');ref=np.load(reference)['torso2'];source=R/'art/horse/Horse_Gaits.blend';rows={}
with bpy.data.libraries.load(str(source),link=False) as (a,b):b.actions=['Horse_Gallop_Phases','Horse_Gallop']
for action in b.actions:
 horse.animation_data.action=action;checks=[]
 for f in range(32):
  s.frame_set(f);bpy.context.view_layer.update();err=float(np.max(np.abs(np.array(horse.matrix_world@horse.pose.bones['Torso2'].matrix)-ref[f])));checks.append({'phase':f,'torso_matrix_error':err})
 rows[action.name]={'actual_frames':list(action.frame_range),'checks':checks,'maximum_error':max(r['torso_matrix_error'] for r in checks),'accepted_under20um':all(r['torso_matrix_error']<2e-5 for r in checks)}
 print('## native clock fixture',action.name,rows[action.name]['maximum_error'],flush=True)
result={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'capture':str(reference),'capture_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),'results':rows,'scope':'Actual current native horse torso at all32 samples against actual original armor capture; not all limb/equipment clearance'}
(H/'gait_clock_regression.json').write_text(json.dumps(result,indent=2));assert not rows['Horse_Gallop_Phases']['accepted_under20um'];assert rows['Horse_Gallop']['accepted_under20um']
