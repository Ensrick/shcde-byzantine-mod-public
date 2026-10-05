"""Derived back shield; preserve the original arm shield and fit bounded mounts."""
import bpy,bmesh,json,math
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
def fit(rig,scene,h,HERE):
 original=bpy.data.objects['Vanguard_Kite_Shield'];shield=original.copy();shield.data=original.data.copy();shield.animation_data_clear();shield.name='Vanguard_Stowed_Kite_Shield_R93';shield.data.name='Vanguard_Stowed_Kite_Shield_R93_Mesh';scene.collection.objects.link(shield)
 strap_slots={i for i,m in enumerate(shield.data.materials) if m.name.startswith('Kite_Shield_Straps')};assert strap_slots,[(i,m.name) for i,m in enumerate(shield.data.materials)]
 bm=bmesh.new();bm.from_mesh(shield.data);faces=[f for f in bm.faces if f.material_index in strap_slots];removed=len(faces);assert removed
 bmesh.ops.delete(bm,geom=faces,context='FACES');bm.to_mesh(shield.data);bm.free();shield.data.update();original.hide_render=True;shield.hide_render=False
 scene.frame_set(1);bpy.context.view_layer.update();pb=rig.pose.bones['spine_03'];tail=rig.matrix_world@pb.matrix@Matrix.Translation((0,pb.bone.length,0));shield.parent=rig;shield.parent_type='BONE';shield.parent_bone='spine_03';shield.matrix_parent_inverse=Matrix.Identity(4)
 def tree(obj):
  v,t=h.c.ac.world_mesh(obj);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
 # Cache actual armor/helmet/belt equipment surfaces at every source phase and midpoint.
 targets=('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Vanguard_Sword_Sheathed','Vanguard_Belt_Scabbard')
 caches={}
 for f in range(1,146,6):
  scene.frame_set(f);bpy.context.view_layer.update();caches[f]={n:tree(bpy.data.objects[n]) for n in targets}
 candidates=sorted([(up,back) for up in (0,.03,.06,.09,.12) for back in (0,.025,.05,.075)],key=lambda p:p[0]**2+p[1]**2);trials=[];chosen=None
 for up,back in candidates:
  wanted=rig.matrix_world@Matrix.Translation((0,.37+back,1.20+up));shield.matrix_basis=tail.inverted()@wanted;hits=[]
  for f,ts in caches.items():
   scene.frame_set(f);bpy.context.view_layer.update();tr=tree(shield);pairs={n:len(tr.overlap(t)) for n,t in ts.items()};pairs={n:v for n,v in pairs.items() if v}
   if pairs:hits.append(dict(frame=f,pairs=pairs))
  trials.append(dict(up=up,back=back,hits=hits))
  if not hits:chosen=dict(up=up,back=back);break
 report=dict(removed_strap_faces=removed,original_arm_shield_preserved=True,cached_pose_count=len(caches),trials=trials,chosen=chosen,scope='Bounded back-shield mount search against actual armor/helmet/belt surfaces, with original arm strap faces removed only in the derived stowed copy; full final equipped checks remain separate.')
 (HERE/'stow_fit.json').write_text(json.dumps(report,indent=2)+'\n');assert chosen,report
 scene.frame_set(1);bpy.context.view_layer.update();print('## R93 stowed shield fit',chosen,'removed strap faces',removed,flush=True);return shield,report
