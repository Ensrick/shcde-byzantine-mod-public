"""Reopen real source arms, equipped hold and deliberately break the safeguards."""
import bpy,json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(own),str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import guard,gear_kit as gk,compare_preservation as cp
reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text());candidate=Path(bpy.data.filepath);fit=json.loads((candidate.parent/'fit.json').read_text());assert cp.sha_file(candidate)==fit['candidate_sha256'];s=bpy.context.scene;s.frame_set(240);rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];arm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace'];original_report=guard.source_guard(rig,arm,reset);negative=[]
def rejects(name,mutate,restore):
 try:
  mutate()
  try:guard.source_guard(rig,arm,reset)
  except guard.ArmViolation as e:negative.append(dict(case=name,rejected=True,reason=str(e)))
  else:raise AssertionError('Guard accepted unsafe '+name)
 finally:restore();bpy.context.view_layer.update()
 guard.source_guard(rig,arm,reset)
p=rig.pose.bones['hand_l'];rot=p.rotation_euler.copy();rejects('left wrist five degree bend',lambda:setattr(p,'rotation_euler',(math.radians(5),0,0)),lambda:setattr(p,'rotation_euler',rot))
p=rig.pose.bones['Lord_R26_L_Elbow'];rot=p.rotation_euler.copy();rejects('elbow sideways rotation',lambda:setattr(p,'rotation_euler',(rot.x,.2,rot.z)),lambda:setattr(p,'rotation_euler',rot))
p=rig.pose.bones['Lord_R26_R_Shoulder'];scale=p.scale.copy();rejects('upper limb stretch',lambda:setattr(p,'scale',(1,1.1,1)),lambda:setattr(p,'scale',scale));loc=p.location.copy();rejects('joint translation',lambda:setattr(p,'location',(.01,0,0)),lambda:setattr(p,'location',loc))
c=p.constraints.get('R26 sealed source-frame bounds');rejects('muted shoulder bound',lambda:setattr(c,'mute',True),lambda:setattr(c,'mute',False));limit=c.max_x;rejects('widened shoulder bound',lambda:setattr(c,'max_x',limit+.2),lambda:setattr(c,'max_x',limit))
c=rig.pose.bones['hand_l'].constraints.get('R26 sealed source-frame bounds');rejects('disabled wrist bound',lambda:setattr(c,'influence',0),lambda:setattr(c,'influence',1))
p=rig.pose.bones['index_01_l'];rot=p.rotation_euler.copy();rejects('changed original finger pose',lambda:setattr(p,'rotation_euler',(rot.x+.1,rot.y,rot.z)),lambda:setattr(p,'rotation_euler',rot))
v=arm.data.vertices[1200];co=v.co.copy();rejects('manual hand or sleeve mesh warp',lambda:setattr(v,'co',co+Vector((.001,0,0))),lambda:setattr(v,'co',co))
v=next(v for v in arm.data.vertices if v.groups);g=v.groups[0];group=arm.vertex_groups[g.group];weight=g.weight;rejects('source skin weight altered',lambda:group.add([v.index],weight*.9,'REPLACE'),lambda:group.add([v.index],weight,'REPLACE'))
mod=arm.modifiers[0];preserve=mod.use_deform_preserve_volume;rejects('skin deformation mode changed',lambda:setattr(mod,'use_deform_preserve_volume',False),lambda:setattr(mod,'use_deform_preserve_volume',preserve))
if 'R26_BODY_RIG' in rig:
 def binding_state(ob):return (ob.parent,ob.parent_type,ob.parent_bone,ob.matrix_parent_inverse.copy(),ob.matrix_basis.copy())
 def restore_binding(ob,state):
  ob.parent,ob.parent_type,ob.parent_bone=state[:3];ob.matrix_parent_inverse=state[3];ob.matrix_basis=state[4]
 oldbinding=binding_state(rig);rejects('arm rig detached from torso',lambda:setattr(rig,'parent',None),lambda:restore_binding(rig,oldbinding))
 oldbinding=binding_state(mace);rejects('mace rebound to rejected old hand',lambda:setattr(mace,'parent',bpy.data.objects['Shared_Humanoid_CC0_Rig']),lambda:restore_binding(mace,oldbinding))
 oldscale=rig.scale.copy();rejects('nonuniform arm rig scaling',lambda:setattr(rig,'scale',(oldscale.x,oldscale.y*1.1,oldscale.z)),lambda:setattr(rig,'scale',oldscale))
# Actual equipped surfaces, not only centre-line/socket targets.
bpy.context.view_layer.update();V,T=gk.world_mesh(arm);assert len(V)==len(arm.data.vertices);names={g.index:g.name for g in arm.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups} for v in arm.data.vertices];contacts={}
for side in ['l','r']:
 ids={i for i,w in enumerate(weights) if sum(v for n,v in w.items() if n=='lowerarm_'+side or n=='hand_'+side or n.endswith('_'+side) and n.startswith(('thumb_','index_','middle_','ring_','pinky_')))>.6};tri=[t for t in T if all(i in ids for i in t)];assert len(ids)>300 and len(tri)>300;tree=BVHTree.FromPolygons(V,tri,all_triangles=True);contacts[side]={}
 for n in ['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard']:
  q,t=gk.world_mesh(bpy.data.objects[n]);contacts[side][n]=len(tree.overlap(BVHTree.FromPolygons(q,t,all_triangles=True)))
 q,t=gk.world_mesh(bpy.data.objects['Lord_R26_Rigid_Bracer_'+side]);bracer=BVHTree.FromPolygons(q,t,all_triangles=True)
 for n in ['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard']:
  q,t=gk.world_mesh(bpy.data.objects[n]);contacts[side]['bracer/'+n]=len(bracer.overlap(BVHTree.FromPolygons(q,t,all_triangles=True)))
# Preserve actual inherited body/head/legs and armor excluding authorized arms,
# rigid bracer replacements and mace reposition. No change to original body walk.
oldrig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bones=cp.digest([(p.name,[list(r) for r in p.matrix],[list(r) for r in p.matrix_basis]) for p in oldrig.pose.bones]);protected=['Male_Peasant_Legs','Lord_R14_Lamellar_Torso','Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Lord_R17_Neck_and_Upper_Chest_Guard']+[o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Lord_Helmet_')];surfaces={n:cp.digest(gk.world_mesh(bpy.data.objects[n])[0].tolist()) for n in protected};source_path=reset['source'];bpy.ops.wm.open_mainfile(filepath=source_path);bpy.context.scene.frame_set(240);bpy.context.view_layer.update();r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];assert bones==cp.digest([(p.name,[list(v) for v in p.matrix],[list(v) for v in p.matrix_basis]) for p in r.pose.bones]);assert surfaces=={n:cp.digest(gk.world_mesh(bpy.data.objects[n])[0].tolist()) for n in protected}
# Actual old wrist bend against its own frozen forearm/hand bind; recorded,
# not excused by checking that the rejected pose had remained unchanged.
baseline={}
for side in ['l','r']:
 lo=r.pose.bones['lowerarm_'+side];hand=r.pose.bones['hand_'+side];neutral=lo.bone.matrix_local.to_3x3().inverted()@hand.bone.matrix_local.to_3x3();d=neutral.inverted()@lo.matrix.to_3x3().normalized().inverted()@hand.matrix.to_3x3().normalized();a=math.degrees(d.to_quaternion().angle);baseline[side]=min(a,360-a)
report=dict(status='PROPOSED static source-arm reset, author visible wrist/arm review pending',candidate=str(candidate),candidate_sha256=fit['candidate_sha256'],reset_sha256=reset['candidate_sha256'],source_arm_guard=original_report,negative_tests=negative,forearm_contacts=contacts,protected_original_actor_and_surfaces_exact=True,baseline_wrist_delta_from_own_bind_deg=baseline,limits='Static equipped hold only. Forearm triangle surface checks do not prove containment or all arm/armor clearance. Original arms and source finger preset are protected; full walk and new cape binding/solve remain separate work.');(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R26 source arm guard and actual equipped audit',json.dumps(report),flush=True)
assert all(v==0 for d in contacts.values() for v in d.values()),'Equipped forearm/bracer contact blocks acceptance'
