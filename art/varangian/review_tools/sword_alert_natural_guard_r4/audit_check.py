"""Saved E-to-A preservation, native legs, grasp, full sampled named surfaces."""
import bpy,json,sys,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_natural_guard_r4';H=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'));import controls
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def md(a,b):return max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];w=[{g.group:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,w
def signature(o):
 m=o.data;h=hashlib.sha256()
 for a,d in [([tuple(v.co) for v in m.vertices],np.float32),([tuple(e.vertices) for e in m.edges],np.int32)]:h.update(np.array(a,d).tobytes())
 h.update(str([tuple(p.vertices) for p in m.polygons]).encode())
 for uv in m.uv_layers:h.update(uv.name.encode());h.update(np.array([tuple(x.uv) for x in uv.data],np.float32).tobytes())
 h.update(str([x.name if x else None for x in m.materials]).encode());h.update(str([(g.name,g.index) for g in o.vertex_groups]).encode());h.update(str([[(g.group,round(g.weight,7)) for g in v.groups] for v in m.vertices]).encode())
 if m.shape_keys:
  for k in m.shape_keys.key_blocks:
   if o.name=='Varangian_Armour_Torso' and (k.name==build.get('fitting_key') or (k.name=='Basis' and not source_shape_names.get(o.name))):continue
   h.update(str((k.name,k.value)).encode());h.update(np.array([tuple(v.co) for v in k.data],np.float32).tobytes())
 h.update(str([(x.name,x.type,x.show_viewport,x.show_render,getattr(x,'vertex_group',None),getattr(x,'invert_vertex_group',None)) for x in o.modifiers]).encode());h.update(str((o.hide_render,o.hide_viewport)).encode());return h.hexdigest()
def image_signature(im):
 return {'size':list(im.size),'packed_payload':[hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in im.packed_files],'path':im.filepath}
def material_signature(m):
 if not m.use_nodes:return str((m.name,tuple(m.diffuse_color)))
 return str((m.name,[(n.name,n.bl_idname,[(s.name,tuple(s.default_value) if hasattr(s.default_value,'__len__') and not isinstance(s.default_value,str) else s.default_value) for s in n.inputs if hasattr(s,'default_value')],getattr(getattr(n,'image',None),'name',None)) for n in m.node_tree.nodes],[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]))
sys.path.insert(0,str(H));import arm_controls as arm;import geometry;import guard_style
build=read(O/'build_receipt_b.json');profile=build['profile'];S=R/build['source'];C=O/build['candidate'];assert sha(S)==build['source_sha256'] and sha(C)==build['candidate_sha256']
fit=read(R/'art/varangian/review/sword_relaxed_idle_r1/fitted.json');soles=read(R/'art/varangian/review/danish_straight_legs_r5/sole_regions.json');hardware=read(R/'art/varangian/review/left_arm_connection_r1/manifest_e.json')['new_hardware']
def scene(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();return sc,bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc,rig=scene(S);source_shape_names={o.name:[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [] for o in bpy.data.objects if o.type=='MESH'};assets={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'};rest={b.name:[list(x) for x in b.matrix_local] for b in rig.data.bones};modes={b.name:b.rotation_mode for b in rig.pose.bones};basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones};images={im.name:image_signature(im) for im in bpy.data.images};materials={m.name:material_signature(m) for m in bpy.data.materials}
protected=[n for n in basis if n in ['hand_l','hand_r','root','pelvis'] or n.startswith(('thigh','calf','foot','ball','VG_ANAT')) or n.startswith(('index','middle','ring','pinky','thumb'))];arms=bpy.data.objects['Male_Peasant_Arms'];av,at,aw=surface(arms);groupnames={g.index:g.name for g in arms.vertex_groups};indices={};skin={}
for side in 'lr':
 indices[side]=[i for i,w in enumerate(aw) if sum(v for g,v in w.items() if groupnames[g]=='hand_'+side or (groupnames[g].endswith('_'+side) and groupnames[g].startswith(('index','middle','ring','pinky','thumb'))))>=.99999];assert len(indices[side])>100
 inv=(rig.matrix_world@rig.pose.bones['hand_'+side].matrix).inverted();skin[side]=np.array([inv@av[i] for i in indices[side]])
board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];sm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@board.matrix_world;wm=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;hm={n:board.matrix_world.inverted()@bpy.data.objects[n].matrix_world for n in hardware};cm={n:(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@bpy.data.objects[n].matrix_world for n in build['kinematic_chest_objects']};feet0={s:rig.matrix_world@rig.pose.bones['foot_'+s].matrix for s in 'lr'}
hinges={}
for side in 'lr':
 s0,e0,w0=[rig.matrix_world@rig.pose.bones[n+'_'+side].head for n in ['upperarm','lowerarm','hand']];u0=(rig.matrix_world@rig.pose.bones['upperarm_'+side].matrix).to_3x3();hinges[side]=u0.inverted()@((e0-s0).cross(w0-e0).normalized())

targets=['Varangian_Armour_BG','Varangian_Armour_Torso','CC0_Head_Only','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']
def contacts():
 decor=[o.name for o in board.children_recursive if o.type=='MESH' and not o.hide_render and o.name not in hardware];surf={n:surface(bpy.data.objects[n]) for n in targets+['Male_Peasant_Arms',board.name,weapon.name]+hardware+decor};trees={n:BVHTree.FromPolygons(v,t,all_triangles=True) for n,(v,t,w) in surf.items()};v,t,w=surf['Male_Peasant_Arms'];left=set(indices['l']);leftt=[tri for tri in t if all(i in left for i in tri)];assert len(leftt)>100;hand=BVHTree.FromPolygons(v,leftt,all_triangles=True);right=set(indices['r']);rightt=[tri for tri in t if all(i in right for i in tri)];assert len(rightt)>100;right_hand=BVHTree.FromPolygons(v,rightt,all_triangles=True)
 record={'hardware':{n:{t:len(trees[n].overlap(trees[t])) for t in targets} for n in hardware},'hardware_hand':{n:len(trees[n].overlap(hand)) for n in hardware},'shield':{n:len(trees[board.name].overlap(trees[n])) for n in targets+['Male_Peasant_Arms']},'weapon':{n:len(trees[weapon.name].overlap(trees[n])) for n in targets+['Male_Peasant_Arms']},'cloak':{n:{t:len(trees[n].overlap(trees[t])) for t in ['Varangian_Armour_BG','Varangian_Armour_Torso','CC0_Head_Only','Male_Peasant_Arms']} for n in targets if 'cloak' in n},'pure_left_hand':{n:len(hand.overlap(trees[n])) for n in targets},'pure_right_hand':{n:len(right_hand.overlap(trees[n])) for n in targets+[board.name]}}
 record['weapon_shield']={n:len(trees[weapon.name].overlap(trees[n])) for n in [board.name]+decor}
 record['shield_decoration']={n:{t:len(trees[n].overlap(trees[t])) for t in targets+['Male_Peasant_Arms']} for n in decor}
 record['forearm_body']={}
 for side in 'lr':
  fv=[];ft=[]
  for objname in ['Male_Peasant_Arms','Varangian_Armour_BG']:
   obj=bpy.data.objects[objname];ov,ot,ow=surf[objname];lowergroups={g.index for g in obj.vertex_groups if g.name=='lowerarm_'+side};ids={i for i,weights in enumerate(ow) if sum(weights.get(g,0) for g in lowergroups)>.75};tris=[tri for tri in ot if all(i in ids for i in tri)];offset=len(fv);fv+=ov;ft += [tuple(i+offset for i in tri) for tri in tris]
  assert len(ft)>100,(side,len(ft));tree=BVHTree.FromPolygons(fv,ft,all_triangles=True);record['forearm_body'][side]={n:len(tree.overlap(trees[n])) for n in ['Varangian_Armour_Torso','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']}
  torso_v,torso_t,torso_w=surf['Varangian_Armour_Torso'];obj=bpy.data.objects['Varangian_Armour_Torso'];gmap={g.index:g.name for g in obj.vertex_groups};armgroups={g for g,n in gmap.items() if n.endswith('_'+side) and n.startswith(('upperarm','lowerarm','hand','clavicle'))};sleeve_ids=[j for j,tri in enumerate(torso_t) if min(sum(torso_w[i].get(g,0) for g in armgroups) for i in tri)>.85];body_tris=[tri for j,tri in enumerate(torso_t) if j not in set(sleeve_ids)];assert body_tris and sleeve_ids
  record.setdefault('forearm_true_body',{})[side]=len(tree.overlap(BVHTree.FromPolygons(torso_v,body_tris,all_triangles=True)))
  record.setdefault('forearm_sleeve_layer',{})[side]=len(tree.overlap(BVHTree.FromPolygons(torso_v,[torso_t[j] for j in sleeve_ids],all_triangles=True)))
 return record,surf
baseline,_=contacts();boardname=board.name;weaponname=weapon.name;source_timeline={}
for j in range(181):
 sf=j/2;sc.frame_set(int(sf),subframe=sf%1);bpy.context.view_layer.update();source_timeline[sf]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
sc.frame_set(0);bpy.context.view_layer.update();(O/'source_preservation_probe.json').write_text(json.dumps({'source_sha256':sha(S),'mesh_signatures':assets,'images':images,'materials':materials,'pure_hand_counts':{s:len(i) for s,i in indices.items()},'baseline_contacts_frame0':baseline},indent=2)+'\n');sc,rig=scene(C);board=bpy.data.objects[boardname];weapon=bpy.data.objects[weaponname];arms=bpy.data.objects['Male_Peasant_Arms'];fail=[]
def demand(ok,message):
 if not ok and message not in fail:fail.append(message)
demand(assets=={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH' and o.name not in build['new_control_shapes']},'Mesh/UV/weights/masks/material slots/shape payload/visibility changed');demand(images=={im.name:image_signature(im) for im in bpy.data.images},'Image dimensions/packed payload changed');demand(materials=={m.name:material_signature(m) for m in bpy.data.materials},'Material nodes/defaults/links changed');demand(modes=={n:rig.pose.bones[n].rotation_mode for n in modes},'Rig modes changed');demand(parents=={n:rig.data.bones[n].parent.name if rig.data.bones[n].parent else None for n in parents},'Native hierarchy changed');demand(max(md(rest[n],rig.data.bones[n].matrix_local) for n in rest)<1e-6,'Rest changed')
patch=read(O/build['fitting_report']);ob=bpy.data.objects[patch['mesh']];key=ob.data.shape_keys.key_blocks[patch['new_shape_key']];basis_key=ob.data.shape_keys.key_blocks[0];demand(key.value==1,'Sleeve fitting disabled');demand(max((p.co-v.co).length for p,v in zip(basis_key.data,ob.data.vertices))<1e-6,'New fitting basis changed original vertices')
for i,p in enumerate(key.data):
 expected=Vector(patch['local_delta'].get(str(i),(0,0,0)));demand((p.co-basis_key.data[i].co-expected).length<2e-6,'Sleeve fitting escaped recorded support')
demand(patch['support_vertices']<900 and patch['maximum_world_displacement_m']<=.052001,'Sleeve fit exceeds predeclared bounds')

print('ACTUAL_PRELOOP_FAILURES',fail,flush=True)
print('SOURCE_SHAPE_NAMES',source_shape_names.get('Varangian_Armour_Torso'),flush=True)
print('CHANGED_ASSETS',[n for n,d in assets.items() if signature(bpy.data.objects[n])!=d],flush=True)
