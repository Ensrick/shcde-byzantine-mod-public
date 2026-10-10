"""Reopen both saved scenes; inspect real mask cut edges at each elbow."""
import bpy,sys,json,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
candidate=Path(bpy.data.filepath)
source=Path('C:/CodexArtBackups/lord-varangian/upper_arm_r20/restored_v3/Lord_Upperarms_R20_Sleeves.blend')
selection=json.loads(Path('C:/CodexArtBackups/lord-varangian/elbow_join_r21/candidate_v1/report.json').read_text())
selected=set(selection['faces']);colored=set(selection['cloth_material_faces'])
def capture():
 actions={a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
 raw={}
 for o in bpy.data.objects:
  if o.type!='MESH' or o.hide_render:continue
  groups={g.index:g.name for g in o.vertex_groups}
  raw[o.name]=dict(geometry=cp.digest([[(v.co[:],[(groups[g.group],g.weight) for g in v.groups if not groups[g.group].startswith('Lord_R21_')]) for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons]]),uv=cp.digest([[list(v.uv) for v in l.data] for l in o.data.uv_layers]),materials=[m.name if m else None for m in o.data.materials],poly_materials=[p.material_index for p in o.data.polygons])
 return actions,raw
def samples():
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects['Male_Peasant_Arms'];cape=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay']
 attr=o.data.attributes.new('R21 original face','INT','FACE');attr.data.foreach_set('value',np.arange(len(o.data.polygons)))
 # Exact original connectivity distinguishes a mask hole from an original mesh seam.
 edges=defaultdict(list)
 for p in o.data.polygons:
  for a,b in p.edge_keys:edges[tuple(sorted((a,b)))].append(p.index)
 mod=next(m for m in o.modifiers if m.type=='MASK');rows=[]
 for i in range(121):
  bpy.context.scene.frame_set(240+i);bpy.context.view_layer.update()
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();present={x.value for x in mesh.attributes['R21 original face'].data};ev.to_mesh_clear()
  cuts=[e for e,fs in edges.items() if len(fs)==2 and sum(f in present for f in fs)==1]
  # Read complete original deformed arm coordinates, not approximate bone/skin coordinates.
  mod.show_viewport=False;bpy.context.view_layer.update();v,_=gk.world_mesh(o);assert len(v)==len(o.data.vertices)
  mod.show_viewport=True;bpy.context.view_layer.update()
  elbow={}
  for side in ['l','r']:
   center=np.array(rig.matrix_world@rig.pose.bones['lowerarm_'+side].head)
   near=[e for e in cuts if np.linalg.norm(v[list(e)].mean(axis=0)-center)<.08]
   elbow[side]=dict(mask_cut_edges=len(near),edges=near)
  cv,cf=gk.world_mesh(cape);av,af=gk.world_mesh(o)
  row=dict(frame=240+i,coverage=len(present&selected),elbow=elbow,cape_contacts=len(BVHTree.FromPolygons(av,af,all_triangles=True).overlap(BVHTree.FromPolygons(cv,cf,all_triangles=True))),bones={b.name:np.array(b.matrix) for b in rig.pose.bones},cape=cp.digest(cv.tolist()),weapon=cp.digest(gk.world_mesh(bpy.data.objects['Lord_Mace'])[0].tolist()))
  if i%10==0:
   row['surfaces']={}
   for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and not ob.hide_render and ob.name!=o.name:
     vv,ff=gk.world_mesh(ob);row['surfaces'][ob.name]=hashlib.sha256(vv.tobytes()+ff.tobytes()).hexdigest()
  rows.append(row)
  if i%30==0:print('## R21 audit',bpy.data.filepath,i,flush=True)
 return rows
ca,cr=capture();cs=samples();bpy.ops.wm.open_mainfile(filepath=str(source));sa,sr=capture();ss=samples()
assert ca==sa
for n,r in sr.items():
 assert cr[n]['geometry']==r['geometry'] and cr[n]['uv']==r['uv'],('Raw geometry/weights/UV changed',n)
 assert cr[n]['materials']==r['materials'],('Slots changed',n)
 assert all(a==b for i,(a,b) in enumerate(zip(cr[n]['poly_materials'],r['poly_materials'])) if n!='Male_Peasant_Arms' or i not in colored),('Protected material face changed',n)
err=0.
for a,b in zip(cs,ss):
 for n,v in a['bones'].items():err=max(err,float(np.abs(v-b['bones'][n]).max()))
 assert a['cape']==b['cape'] and a['weapon']==b['weapon']
 if 'surfaces' in a:assert a['surfaces']==b['surfaces']
 assert a['coverage']==len(selected)
 assert all(x['mask_cut_edges']==0 for x in a['elbow'].values()),('Elbow cut remains',a['frame'],a['elbow'])
assert err==0
baseline={side:max(r['elbow'][side]['mask_cut_edges'] for r in ss) for side in ['l','r']}
assert max(baseline.values())>0,'Baseline must fail elbow cut regression'
report=dict(status='PROPOSED; author visual verdict pending',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),poses=121,baseline_mask_cut_edges_near_elbow=baseline,candidate_mask_cut_edges_near_elbow={side:max(r['elbow'][side]['mask_cut_edges'] for r in cs) for side in ['l','r']},selection=len(selected),baseline_min_present=min(r['coverage'] for r in ss),candidate_min_present=min(r['coverage'] for r in cs),arm_cape_contacts_max=max(r['cape_contacts'] for r in cs),whole_bone_error=err,actions_preserved=len(sa),raw_geometry_uv_weights_preserved=True,weapon_cape_exact=True,other_surfaces_exact_at_13_poses=True,limits=['Cut-edge test uses exact source connectivity within80mm of actual elbow; original donor mesh seams are not counted as mask gaps.','Visual review still required for garment/bracer fit. Only saved walking action evaluated, not other actions or game integration.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R21 complete audit',json.dumps(report),flush=True)
