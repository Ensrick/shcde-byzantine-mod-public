"""Keep A reproducible; apply the measured constant2mm clasp seating allowance."""
from pathlib import Path
import bpy, json, sys
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent
R=H.parents[4]
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
failed=n.read(H/'_work/failure_A/candidate_receipt.json')
check=n.read(H/'_work/failure_A/checks.json')
diag=n.read(H/'contact_diagnosis.json')
assert check['maximum_actual_triangle_crossings']==13 and diag['baseline_RED']
assert all(next(x for x in row['surface_translations'] if x['normal_translation_mm']==2)['actual_triangle_pairs']==0 for row in diag['rows'])
path=R/failed['source']
assert n.sha(path)==failed['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(path))
s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
before=n.protected();states={o.name:n.c.state(o) for o in s.objects}
ob=bpy.data.objects[failed['clasp']]
assert not ob.animation_data or not ob.animation_data.action
ob.rotation_mode='QUATERNION'
previous=None;expected=[]
for row in failed['expected']:
    frame=row['frame'];world=np.array(row['world'])
    normal=world[:3,2].copy();normal/=np.linalg.norm(normal)
    world[:3,3]+=normal*.002
    s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
    ob.matrix_world=Matrix(world)
    loc,rot,scale=ob.matrix_basis.decompose()
    if previous is not None and previous.dot(rot)<0:rot.negate()
    previous=rot.copy()
    ob.location,ob.rotation_quaternion,ob.scale=loc,rot,scale
    for prop in ['location','rotation_quaternion','scale']:ob.keyframe_insert(prop,frame=frame)
    expected.append({'frame':frame,'world':world.tolist()})
action=ob.animation_data.action
action.name='Cataphract_R115_Downward_Clasp_Surface_Seating_B'
for fc in action.fcurves:
    for key in fc.keyframe_points:key.interpolation='LINEAR'
s.frame_set(0);bpy.context.view_layer.update();after=n.protected()
for key,values in before.items():assert all(after[key].get(name)==val for name,val in values.items()),key
assert set(after['actions'])-set(before['actions'])=={action.name}
assert all(n.c.state(bpy.data.objects[name])==val for name,val in states.items() if name!=ob.name)
dest=H/'_work/Cataphract_Downward_Current_B.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
rec=dict(failed,scene=dest.relative_to(R).as_posix(),scene_sha256=n.sha(dest),action=action.name,
         expected=expected,source_protected=before,source_object_states=states,
         failed_A={'scene':failed['scene'],'sha256':failed['scene_sha256'],'saved_check_sha256':n.sha(H/'_work/failure_A/checks.json')},
         seating_allowance_m=.002,diagnosis_sha256=n.sha(H/'contact_diagnosis.json'),
         scope='Same approved fitting and original full downward action/physics; measured constant2mm clasp allowance only. Failed A retained. Actual saved401-phase geometry and complete visual review pending.')
(H/'candidate_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')
assert n.sha(path)==failed['source_sha256']
print('## Downward source B',rec['scene_sha256'],flush=True)
