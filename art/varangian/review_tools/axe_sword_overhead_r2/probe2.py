import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/axe_sword_overhead_r2';O.mkdir(exist_ok=True)
S=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend';D=R/'art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend'
def mat(m):return [list(r) for r in m]
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
x={'current':{'basis':{b.name:mat(b.matrix_basis) for b in rig.pose.bones},'rest':{b.name:mat(b.matrix_local) for b in rig.data.bones},'objects':{o.name:{'type':o.type,'visible':not o.hide_render,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'bone':o.parent_bone,'modifiers':[(m.name,m.type,m.object.name if m.type=='ARMATURE' and m.object else None) for m in o.modifiers]} for o in bpy.data.objects}},'sources':{p.relative_to(R).as_posix():hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in [S,D]}}
bpy.ops.wm.open_mainfile(filepath=str(D),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rows=[]
for f in [25,41,43,49,55,59,73]:
 sc.frame_set(f);bpy.context.view_layer.update();rows.append({'f':f,'hands':{n:{'basis':mat(rig.pose.bones[n].matrix_basis),'current_difference':max(abs(a-b) for ar,br in zip(rig.pose.bones[n].matrix_basis,Matrix(x['current']['basis'][n])) for a,b in zip(ar,br))} for n in ['hand_r','hand_l']},'bones':len(rig.pose.bones)})
x['sword']={'frames':[sc.frame_start,sc.frame_end],'action':rig.animation_data.action.name,'constraints':{b.name:[c.type for c in b.constraints] for b in rig.pose.bones if b.constraints},'samples':rows};(O/'probe.json').write_text(json.dumps(x,indent=2));print('SWORD_PROBE',json.dumps({k:v for k,v in x['sword'].items() if k!='samples'}));print('HAND_DIFFERENCES',[(r['f'],[(n,d['current_difference']) for n,d in r['hands'].items()]) for r in rows])
