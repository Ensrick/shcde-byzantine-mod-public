"""Reopen actual source/candidate; preserve complete action and check new arrow."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H),str(H.parent/'design_r67'),str(H.parent/'design_r70'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/review/shield_collision_r71')]
from build import frame,surface as reference_surface,anchor_pose,sha
import bulk_surface,grip_contacts
surface=bulk_surface.surface
import common as c
from contact_geometry import crossing_pairs
S=json.loads((H/'scene_receipt.json').read_text());probe='probe' in sys.argv
phases=[1,14,15,32.5,40.5,73,113,153,193,213,233] if probe else [1+k/2 for k in range(465)]
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def action_signature(a):
 return [(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points]) for fc in a.fcurves]
def mesh_fingerprint(o):
 h=hashlib.sha256();d=o.data
 def values(collection,field,width,dtype):
  a=np.empty(len(collection)*width,dtype=dtype);collection.foreach_get(field,a);h.update(a.tobytes())
 values(d.vertices,'co',3,np.float32);values(d.edges,'vertices',2,np.int32)
 values(d.loops,'vertex_index',1,np.int32);values(d.polygons,'loop_start',1,np.int32);values(d.polygons,'loop_total',1,np.int32)
 values(d.polygons,'material_index',1,np.int32)
 for uv in d.uv_layers:h.update(uv.name.encode());values(uv.data,'uv',2,np.float32)
 h.update(digest({'groups':[g.name for g in o.vertex_groups],'weights':[[[g.group,g.weight] for g in v.groups] for v in d.vertices]}).encode())
 if d.shape_keys:
  for key in d.shape_keys.key_blocks:h.update(key.name.encode());values(key.data,'co',3,np.float32)
 return h.hexdigest()
def assets():
 return {'meshes':{o.name:mesh_fingerprint(o) for o in bpy.context.scene.objects if o.type=='MESH' and o.name!=S['arrow']},
  'curves':{o.name:digest({'dimensions':o.data.dimensions,'bevel':o.data.bevel_depth,'splines':[[sp.type,[list(p.co) for p in sp.points],[list(p.co) for p in sp.bezier_points]] for sp in o.data.splines]}) for o in bpy.context.scene.objects if o.type=='CURVE'},
  'rigs':{o.name:{b.name:[list(r) for r in b.matrix_local] for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'},
  'objects':{o.name:c.state(o) for o in bpy.context.scene.objects if o.name!=S['arrow']},
  'materials':{m.name:c.material_hash(m) for m in bpy.data.materials},
  'actions':{a.name:digest(action_signature(a)) for a in bpy.data.actions}}
protected={};baseline_assets=None;arrow_rows=[];failures=[];max_hold=0.;held=None
for label,path in [('source',S['source']),('candidate',S['scene'])]:
 assert sha(path)==S['source_sha256' if label=='source' else 'sha256'];bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;frame(1)
 current_assets=assets()
 if label=='source':baseline_assets=current_assets
 else:
  for kind in baseline_assets:
   if kind=='materials' or kind=='actions':
    assert all(current_assets[kind].get(n)==v for n,v in baseline_assets[kind].items()),('preservation',kind)
   else:assert current_assets[kind]==baseline_assets[kind],('preservation',kind)
 visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o.name!=S['arrow']]
 rigs=[o for o in s.objects if o.type=='ARMATURE']
 for k,f in enumerate(phases):
  frame(f);dg=bpy.context.evaluated_depsgraph_get();state={}
  for o in visible:
   ev=o.evaluated_get(dg);mesh=ev.to_mesh();mesh.calc_loop_triangles()
   coords=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',coords)
   tris=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32);mesh.loop_triangles.foreach_get('vertices',tris)
   if len(coords):
    box=np.asarray(ev.bound_box);points=coords.reshape(-1,3)
    assert np.all(points.min(0)>=box.min(0)-3e-6) and np.all(points.max(0)<=box.max(0)+3e-6),('evaluated broad-phase bounds do not contain actual mesh',o.name,f)
   state[o.name]=hashlib.sha256(coords.tobytes()+tris.tobytes()+np.asarray(ev.matrix_world,dtype=np.float32).tobytes()).hexdigest();ev.to_mesh_clear()
  for o in rigs:state['rig:'+o.name]=digest({b.name:[list(row) for row in b.matrix_basis] for b in o.pose.bones})
  if label=='source':protected[f]=state
  else:assert state==protected[f],('protected actual action differs',f)
  if k%64==0:print('## exact old geometry/rig action',label,f,flush=True)
 if label=='candidate':
  cache_proof=bulk_surface.compare(reference_surface,[bpy.data.objects[n] for n in [S['arrow'],S['anchor']['object'],'Mameluke_Seljuk_Eagle_Shield_R28']])
  arrow=bpy.data.objects[S['arrow']];local_z=np.array([v.co.z for v in arrow.data.vertices]);exposed=np.flatnonzero(local_z>=.025);assert len(exposed)>10
  # All original collision/render geometry stays evaluated, including cloth.
  for k in range(929 if not probe else len(phases)):
   f=1+k/4 if not probe else phases[k];frame(f);p,m=anchor_pose(S['anchor']);axis=m@Vector(S['anchor']['outward_local'])
   error=(arrow.matrix_world.translation-p).length;angle=arrow.matrix_world.to_3x3().col[2].angle(axis)
   av,at=surface(arrow);av=np.asarray(av);at=np.asarray(at,dtype=np.int32)
   used=np.unique(at);lo=av[used].min(0);hi=av[used].max(0);exposed_min=float(av[exposed,2].min());hits={};entry_contacts={}
   tree=BVHTree.FromPolygons(av.tolist(),at.tolist(),all_triangles=True)
   for o in visible:
    if o.name==S['blood']:continue
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bound=np.asarray([ev.matrix_world@Vector(p) for p in ev.bound_box])
    if np.any(bound.max(0)<lo) or np.any(bound.min(0)>hi):continue
    bv,bt=surface(o);bv=np.asarray(bv);bt=np.asarray(bt,dtype=np.int32)
    if not len(bt):continue
    bu=np.unique(bt)
    if np.any(bv[bu].max(0)<lo) or np.any(bv[bu].min(0)>hi):continue
    other=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True);pairs=tree.overlap(other)
    count=crossing_pairs(av,at,bv,bt,pairs)
    if count and o.name in [S['anchor']['object'],'Kenchoo_Body_CC0_Gaits_PROOF']:
     # A shaft side face spans the buried AND exposed region. Classify actual
     # physical crossing positions, never a face's remote vertex extent.
     points=grip_contacts.points(av,at,bv,bt,pairs);assert len(points)>0
     inverse=np.asarray(arrow.matrix_world.inverted());local=points@inverse[:3,:3].T+inverse[:3,3]
     beyond=int((local[:,2]>.025).sum())
     entry_contacts[o.name]={'actual_crossing_points':len(points),'local_z_min_m':float(local[:,2].min()),'local_z_max_m':float(local[:,2].max()),'points_beyond_entry_25mm':beyond}
     count=beyond
    if count:hits[o.name]=count
   drift=0.
   if f>=193:
    if held is None:held=av.copy()
    else:drift=float(np.max(np.abs(av-held)))
    max_hold=max(max_hold,drift)
   blood=bpy.data.objects[S['blood']]
   row={'frame':f,'anchor_error_m':error,'axis_error_rad':angle,'minimum_exposed_z_m':exposed_min,'unintended_arrow_surface_crossings':hits,'intentional_measured_entry_contacts':entry_contacts,'arrow_hold_drift_m':drift}
   arrow_rows.append(row)
   if error>1e-5 or angle>.002 or exposed_min<-.002 or hits or drift>2e-5 or (f>=73 and (blood.scale-Vector((1,1,1))).length>1e-6):failures.append(row)
   if k%64==0:
    (H/'check_progress.json').write_text(json.dumps({'scene_sha256':S['sha256'],'checked':len(arrow_rows),'failed_samples':failures},indent=2))
    print('## actual arrow phase',f,'failures',len(failures),flush=True)
out={'scene_sha256':S['sha256'],'source_sha256':S['source_sha256'],'protected_samples_per_scene':len(phases),'protected_categories':list(baseline_assets),
 'protected_actual_visible_surfaces':len(visible),'arrow_samples':len(arrow_rows),'arrow_checks':arrow_rows,'failed_samples':failures,'arrow_hold_max_drift_m':max_hold,
 'evaluated_broad_phase_bounds_actual_surface_checks':len(phases)*len(visible)*2,
 'maximum_anchor_error_m':max(r['anchor_error_m'] for r in arrow_rows),'maximum_axis_error_rad':max(r['axis_error_rad'] for r in arrow_rows),
 'minimum_exposed_arrow_z_m':min(r['minimum_exposed_z_m'] for r in arrow_rows),'blood_full_from':73,
 'bulk_surface_actual_reference_proof':cache_proof,
 'limitations':'Discrete half-phase original action preservation and quarter-phase arrow surface/floor/attachment checks; intentional embedded shaft/head penetrates host shell/horse only within first25mm outward of entry. No continuous containment, natural-motion, other loadout/palette or game acceptance claim.',
 'status':'NUMERICAL PASS; author visual approval pending' if not failures else 'REVISE; new arrow contact/attachment failure','installed':False}
(H/('probe_checks.json' if probe else 'saved_checks.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
assert not failures,failures[:5]
assert sha(S['source'])==S['source_sha256']
print('## exact old action preserved; arrow checked',len(arrow_rows),'samples',flush=True)
