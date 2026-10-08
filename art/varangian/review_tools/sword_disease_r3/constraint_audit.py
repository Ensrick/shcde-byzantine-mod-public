import bpy,json,math
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r3';d=json.loads((O/'body_physics.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/'Body_Bullet_Authoring.blend'),load_ui=False)
rows=[]
for f in [0,1,2,3,4,5,6,12,30,45,60,90,132]:
    for n in ['clavicle_l','upperarm_l','lowerarm_l','shield']:
        spec=next(j for j in d['joints'] if j['child']==n);parent=spec['parent'];j=bpy.data.objects['Joint '+spec['label']].rotation_quaternion
        qs={k:Matrix(d['rows'][f]['matrices'][k]).to_quaternion()@Matrix(d['rows'][0]['matrices'][k]).to_quaternion().inverted() for k in [parent,n]}
        rel=j.inverted()@qs[parent].inverted()@qs[n]@j
        rows.append({'frame':f,'joint':n,'relative_joint_frame_XYZ_deg':[math.degrees(x) for x in rel.to_euler('XYZ')],'limits':spec['limits'],'fixed':spec['fixed']})
(O/'constraint_audit.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[-3:]),flush=True)
