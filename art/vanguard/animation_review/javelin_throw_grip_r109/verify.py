"""Independent reopened source/candidate regression across complete action."""
import bpy,json,hashlib,sys,gc,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();spares=list(m['changes']);frames=[m['frames'][0]+i*.0625 for i in range((m['frames'][1]-m['frames'][0])*16+1)]
def curves(action,exclude=()):
 if action is None:return None
 result={}
 for c in ac.channelbag(action).fcurves:
  if c.data_path in exclude:continue
  vals=[]
  for attr in ('co','handle_left','handle_right'):
   arr=np.empty(len(c.keyframe_points)*2,dtype=np.float32);c.keyframe_points.foreach_get(attr,arr);vals.append(arr.tobytes())
  result[c.data_path,c.array_index]=(c.extrapolation,vals,[(p.interpolation,p.easing,p.handle_left_type,p.handle_right_type) for p in c.keyframe_points])
 return result
def geom(o):
 d={'v':[list(v.co) for v in o.data.vertices],'f':[list(p.vertices) for p in o.data.polygons],'m':[p.material_index for p in o.data.polygons],'slots':[x.name for x in o.data.materials],'uv':[[list(d.uv) for d in layer.data] for layer in o.data.uv_layers],'weights':[[(g.group,round(g.weight,7)) for g in v.groups] for v in o.data.vertices]}
 return hashlib.sha256(json.dumps(d,separators=(',',':')).encode()).hexdigest()
def pose():return {b.name:np.array(b.matrix_basis) for b in rig.pose.bones}
def assembly(o):
 return {'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'parent_inverse':np.array(o.matrix_parent_inverse).tolist(),'constraints':[(c.type,c.name,c.target.name if hasattr(c,'target') and c.target else None,getattr(c,'subtarget',None),c.influence) for c in o.constraints]}
protected=['Vanguard_Kite_Shield','Vanguard_Javelin_Throw','R84_Right_Palm_Javelin_Socket'];names=spares+protected
assert sha(m['baseline_scene'])==m['baseline_sha256'];bpy.ops.wm.open_mainfile(filepath=m['baseline_scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
scene.frame_set(m['frames'][0]);bpy.context.view_layer.update()
geometry={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH'};source_curves={n:curves(bpy.data.objects[n].animation_data.action if bpy.data.objects[n].animation_data else None,('location',) if n in spares else ()) for n in [rig.name]+names};assemblies={n:assembly(bpy.data.objects[n]) for n in names};source=[];baseline_error=0.
for f in frames:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix;props={n:(np.array(bpy.data.objects[n].matrix_world),bpy.data.objects[n].hide_render,[c.influence for c in bpy.data.objects[n].constraints]) for n in names}
 for n in spares:
  actual=hand.inverted()@bpy.data.objects[n].matrix_world;axis=actual.to_3x3().col[2].normalized();e=actual@Vector(m['changes'][n]['mesh_axis_point'])-Vector(m['changes'][n]['target_in_original_hand']);baseline_error=max(baseline_error,(e-axis*e.dot(axis)).length)
 source.append((pose(),props))
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();assert sha(m['scene'])==m['sha256'];bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
scene.frame_set(m['frames'][0]);bpy.context.view_layer.update()
assert {o.name:geom(o) for o in bpy.data.objects if o.type=='MESH'}==geometry
assert {n:curves(bpy.data.objects[n].animation_data.action if bpy.data.objects[n].animation_data else None,('location',) if n in spares else ()) for n in [rig.name]+names}==source_curves
assert {n:assembly(bpy.data.objects[n]) for n in names}==assemblies
def tree(o,exclude_hands=False):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
 if exclude_hands:
  groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
 tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();assert tt;return BVHTree.FromPolygons(vv,tt,all_triangles=True)
targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed'];targets=[n for n in targets if not bpy.data.objects[n].hide_render]
rows=[];maxpose=maxprotected=maxrot=maxshaft=0.;minfloor=1e9;minseparation=1e9;grip_extents={}
for index,f in enumerate(frames):
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();poses,props=source[index];hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix
 for n,p in poses.items():maxpose=max(maxpose,float(np.max(np.abs(np.array(rig.pose.bones[n].matrix_basis)-p))))
 for n in names:
  o=bpy.data.objects[n];world=np.array(o.matrix_world);old,hidden,influences=props[n];assert o.hide_render==hidden and [c.influence for c in o.constraints]==influences
  if n in protected:maxprotected=max(maxprotected,float(np.max(np.abs(world-old))))
  else:
   maxrot=max(maxrot,float(np.max(np.abs(world[:3,:3]-old[:3,:3]))));actual=hand.inverted()@o.matrix_world;axis=actual.to_3x3().col[2].normalized();e=actual@Vector(m['changes'][n]['mesh_axis_point'])-Vector(m['changes'][n]['target_in_original_hand']);maxshaft=max(maxshaft,(e-axis*e.dot(axis)).length);minfloor=min(minfloor,min((o.matrix_world@v.co).z for v in o.data.vertices))
   ids={v for p in o.data.polygons if p.material_index==0 for v in p.vertices};assert len(ids)==120 and o.data.materials[0].name=='Vanguard_Javelin_Wood'
   target_local=o.matrix_world.inverted()@(hand@Vector(m['changes'][n]['target_in_original_hand']));zmin=min(o.data.vertices[v].co.z for v in ids);zmax=max(o.data.vertices[v].co.z for v in ids);assert zmin<=target_local.z<=zmax;grip_extents[n]={'wooden_haft_z':[zmin,zmax],'last_target_z':target_local.z}
 # Contact test at quarter frames, including all fitted keys and in-between.
 if index%4==0:
  body={n:tree(bpy.data.objects[n],n=='Male_Peasant_Arms') for n in targets};pt={n:tree(bpy.data.objects[n]) for n in spares};hits={}
  for n,t in pt.items():
   for b,bt in body.items():
    overlap=t.overlap(bt)
    if overlap:hits[n+'/'+b]=len(overlap)
   for other in ('Vanguard_Kite_Shield','Vanguard_Javelin_Throw'):
    if bpy.data.objects[other].hide_render:continue
    overlap=t.overlap(tree(bpy.data.objects[other]))
    if overlap:hits[n+'/'+other]=len(overlap)
  overlap=pt[spares[0]].overlap(pt[spares[1]])
  if overlap:hits['spare/spare']=len(overlap)
  rows.append({'frame':f,'hits':hits})
 if index%320==0:print('## R109 saved phase',f,'shaft error',maxshaft,'hits',sum(bool(r['hits']) for r in rows),flush=True)
result={'sha256':m['sha256'],'pose_samples':len(frames),'contact_samples':len(rows),'protected_mesh_count':len(geometry),'source_action_curves_exact':True,'spare_rotation_scale_and_visibility_curves_exact':True,'original_assembly_constraints_preserved':True,'baseline_maximum_actual_shaft_error_m':baseline_error,'maximum_all_body_local_basis_error':maxpose,'maximum_shield_throw_socket_world_matrix_error':maxprotected,'maximum_spare_rotation_scale_error':maxrot,'maximum_actual_shaft_to_target_error_m':maxshaft,'minimum_spare_floor_m':minfloor,'grip_section_extents':grip_extents,'rows':rows,'scope':'All original body/finger curves and bone bases; all mesh/UV/weight/material-slot signatures; protected shield, animated right throw/socket, constraints and visibility. Actual shaft fitting and wooden-haft axial span sampled every sixteenth frame; spare-only surface pairs checked each quarter frame. Grasping hand/finger surfaces excluded; not continuous collision, closed-volume containment, anatomy certification or native/game timing.'}
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n');assert baseline_error>.03,'Source defect must reproduce'
assert maxpose<2e-5 and maxprotected<2e-5 and maxrot<2e-5 and maxshaft<2e-5 and minfloor>.02
assert not any(r['hits'] for r in rows),[r for r in rows if r['hits']][:4]
print('## R109 reopened preservation and spare contact gates passed',flush=True)
