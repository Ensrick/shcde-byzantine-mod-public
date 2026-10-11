"""Reopen and check every moving native phase, not only the static carry."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/varangian_base/arm_reset_r26')]
import gear_kit as gk,compare_preservation as cp,anim_cookbook as ac
from guard import source_guard
sys.path.insert(0,str(Path(__file__).parent))
from clavicle_guard import check_clavicles
path=Path(bpy.data.filepath);s=bpy.context.scene;rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());s.frame_set(240);bpy.context.view_layer.update()
guard=source_guard(rig,arm,reset);relative=np.array(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix)
profile=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['clavicle_profile']
clavicle_guard=check_clavicles(rig,profile)
caps=bpy.data.objects['Lord_R28_Original_Quaternius_Sleeves'];assert len(caps.data.polygons)==1288
assert caps.parent==rig and len(caps.modifiers)==1 and caps.modifiers[0].type=='ARMATURE' and caps.modifiers[0].object==rig and caps.modifiers[0].use_deform_preserve_volume
assert max(abs(a-b) for ra,rb in zip(caps.matrix_world,arm.matrix_world) for a,b in zip(ra,rb))<1e-6
rejection=[]
for name in profile:
 p=rig.pose.bones[name];old=p.rotation_euler.y;p.rotation_euler.y=math.radians(45)
 try:
  check_clavicles(rig,profile);raise RuntimeError('Unsafe clavicle passed')
 except AssertionError:rejection.append(dict(probe=name+' raw 45 degree protraction',rejected=True))
 finally:p.rotation_euler.y=old
c=rig.pose.bones['Lord_R28_Clavicle_l'].constraints['R28 sealed clavicle protraction'];old=c.min_y;c.min_y=-math.pi
try:
 check_clavicles(rig,profile);raise RuntimeError('Widened clavicle guard passed')
except AssertionError:rejection.append(dict(probe='Widened clavicle envelope',rejected=True))
finally:c.min_y=old
bpy.context.view_layer.update();check_clavicles(rig,profile);source_guard(rig,arm,reset)
names={g.index:g.name for g in arm.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups} for v in arm.data.vertices]
parts={};V,T=gk.world_mesh(arm)
for side in ['l','r']:
 ids={i for i,w in enumerate(weights) if sum(v for n,v in w.items() if n=='lowerarm_'+side or n=='hand_'+side or n.endswith('_'+side) and n.startswith(('thumb_','index_','middle_','ring_','pinky_')))>.6}
 parts[side]=[t for t in T if all(i in ids for i in t)];assert len(parts[side])>300
def tree(o):return BVHTree.FromPolygons(*gk.world_mesh(o),all_triangles=True)
targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R17_Neck_and_Upper_Chest_Guard'];samples=[]
skirt_object=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];_,skirt_triangles=gk.world_mesh(skirt_object)
visible_lower=[t for t in skirt_triangles if all(skirt_object.data.vertices[i].co.z<.80 for i in t)];assert len(visible_lower)>500
for f in ([240.] if 'static' in out.name else np.arange(240,360.01,.5)):
 s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();source_guard(rig,arm,reset);check_clavicles(rig,profile)
 pair=float(np.max(abs(np.array(mace.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['hand_l'].matrix)-relative)));assert pair<2e-5
 if f%1==0:
  trees={n:tree(bpy.data.objects[n]) for n in targets};V,_=gk.world_mesh(arm);sk=tree(bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt']);contacts={}
  for side in parts:
   for label,t in [('forearm',BVHTree.FromPolygons(V,parts[side],all_triangles=True)),('bracer',tree(bpy.data.objects['Lord_R26_Rigid_Bracer_'+side]))]:contacts[side+'/'+label]={n:len(t.overlap(b)) for n,b in trees.items()}
  lower=BVHTree.FromPolygons(gk.world_mesh(skirt_object)[0],visible_lower,all_triangles=True);leg_pairs=len(lower.overlap(tree(bpy.data.objects['Male_Peasant_Legs'])))
  samples.append(dict(frame=float(f),pair_error=pair,skirt={n:len(sk.overlap(trees[n])) for n in targets[:3]},visible_lower_skirt_pants_pairs=leg_pairs,arms=contacts))
  if 'static' in out.name:
   (out/'static.json').write_text(json.dumps(samples[-1],indent=2));print('## R28 static diagnostic',json.dumps(samples[-1]),flush=True);sys.exit(0)
 if f%30==0:print('## R28 moving guard and contact phase',f,flush=True)
report=dict(candidate=str(path),candidate_sha256=cp.sha_file(path),guard=guard,native_checks=241,surface_checks=121,samples=samples,max_visible_lower_skirt_pants_pairs=max(x['visible_lower_skirt_pants_pairs'] for x in samples),max_skirt={n:max(x['skirt'][n] for x in samples) for n in targets[:3]},max_arms={p:{n:max(x['arms'][p][n] for x in samples) for n in targets} for p in samples[0]['arms']},scope='Actual skirt and forearm/bracer surface intersections, full walk, half-frame source joint/grip safeguards. Lower skirt/pants coverage includes triangles wholly below raw .80m; concealed waist attachment not assessed against pants. Not full garment containment/cape clearance/all actions.')
report.update(clavicle_guard=clavicle_guard,clavicle_profile=profile,rejection_tests=rejection)
def socket(x):
 if hasattr(x,'__iter__') and not isinstance(x,str):return list(x)
 return x if isinstance(x,(str,float,int,bool)) else str(x)
def snapshot():
 body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ad=body.animation_data
 return dict(actions={a.name:cp.digest([(c.data_path,c.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in c.keyframe_points]) for c in ac.channelbag(a).fcurves]) for a in bpy.data.actions},
 body={'rest':cp.digest({b.name:[list(r) for r in b.matrix_local] for b in body.data.bones}),'active_action':ad.action.name,'active_slot':ad.action_slot.identifier},
 materials={m.name:cp.digest(dict(diffuse=list(m.diffuse_color),nodes=None if not m.use_nodes else [(n.name,n.bl_idname,[(i.name,socket(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]) for n in m.node_tree.nodes],links=None if not m.use_nodes else [(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links])) for m in bpy.data.materials},
 meshes={o.name:cp.digest(dict(vertices=None if o.name=='Lord_R12_Articulated_Lamellar_Skirt' else [list(v.co) for v in o.data.vertices],faces=[list(p.vertices) for p in o.data.polygons],material_indices=[p.material_index for p in o.data.polygons],uv=[[list(x.uv) for x in u.data] for u in o.data.uv_layers],slots=[m.name if m else None for m in o.data.materials],object_slots=[m.material.name if m.material else None for m in o.material_slots],weights=None if o.name=='Lord_R12_Articulated_Lamellar_Skirt' else [{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices])) for o in bpy.data.objects if o.type=='MESH'})
s.frame_set(240);bpy.context.view_layer.update();now=snapshot()
base=Path('C:/CodexArtBackups/lord-varangian/carry_waist_r27/candidate_v7/Lord_R27_Carry_Waist.blend');bpy.ops.wm.open_mainfile(filepath=str(base));original=snapshot()
report['preservation']={k:[n for n in set(now[k])|set(original[k]) if now[k].get(n)!=original[k].get(n)] for k in now};report['source']=str(base);report['source_sha256']=cp.sha_file(base)
assert report['preservation']['meshes']==['Lord_R28_Original_Quaternius_Sleeves'],report['preservation']
report['declared_new_meshes']=report['preservation']['meshes'];report['preservation']['meshes']=[]
assert not any(report['preservation'].values()),report['preservation']
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R28 saved moving audit',json.dumps({k:report[k] for k in ['max_skirt','max_arms','preservation']}),flush=True)
