import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_relaxed_idle_r1';O.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mat(m):return [list(x) for x in m]
S=R/'art/varangian/review/sword_walk_carry_loop_r1/candidate.blend';assert sha(S)=='ab8377bc804c546ccedb4e750d7d2c6e73fa13355fcfb091bfe862cf56a9e4b0'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(15);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
def pose():return {b.name:{'q':list(b.rotation_quaternion),'loc':list(b.location),'scale':list(b.scale),'euler':list(b.rotation_euler),'mode':b.rotation_mode,'basis':mat(b.matrix_basis),'matrix':mat(b.matrix)} for b in rig.pose.bones}
w=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];s=bpy.data.objects['Varangian_Core_sword_shield_Shield'];chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
r={'source':str(S.relative_to(R)),'source_sha256':sha(S),'pose_frame':15,'pose':pose(),'rig_world':mat(rig.matrix_world),'weapon_in_hand':mat((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@w.matrix_world),'shield_in_forearm':mat((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@s.matrix_world),'clasps':{o.name:mat(chest.inverted()@o.matrix_world) for o in bpy.data.objects if o.type=='MESH' and 'clasp' in o.name.lower()},'cloth_inventory':[]}
for o in bpy.data.objects:
 if o.type=='MESH' and ('cloak' in o.name.lower() or 'mantle' in o.name.lower() or 'drape' in o.name.lower()):r['cloth_inventory'].append({'name':o.name,'vertices':len(o.data.vertices),'hide_render':o.hide_render,'parent':o.parent.name if o.parent else None,'modifiers':[{'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render} for m in o.modifiers],'keys':[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []})
cal=json.loads((R/'art/varangian/review/onehand_walk_r1/calibration.json').read_text(encoding='utf-8'));rest=cal['scenes']['sword'];T=R/rest['path'];assert sha(T)==rest['sha256'];bpy.ops.wm.open_mainfile(filepath=str(T),load_ui=False);sc=bpy.context.scene;sc.frame_set(1);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();r['rest_source']=rest['path'];r['rest_source_sha256']=sha(T);r['rest_chest']=mat(rig.matrix_world@rig.pose.bones['spine_03'].matrix);r['rest_cloak']={}
for name in ['Broad shoulder drape and clasp fronts','Varangian back mantle | Corrective bake']:
 o=bpy.data.objects[name];saved=[(m,m.show_viewport,m.show_render) for m in o.modifiers]
 for m,_,_ in saved:m.show_viewport=False;m.show_render=False
 bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();r['rest_cloak'][name]=[list(e.matrix_world@v.co) for v in mesh.vertices];e.to_mesh_clear()
 for m,v,re in saved:m.show_viewport=v;m.show_render=re
(O/'inventory.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print('IDLE_INVENTORY',json.dumps(r['cloth_inventory']),flush=True)
