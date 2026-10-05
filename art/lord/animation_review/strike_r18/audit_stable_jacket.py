"""Reopen both scenes and compare unaffected motion and body regions."""
import bpy,json,hashlib,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ART=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ART/'tools'))
import anim_cookbook as ac,gear_kit as gk
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19');meta=json.loads((ROOT/'jacket_fix.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def motion():
 return {a.name:hashlib.sha256(json.dumps([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in ac.channelbag(a).fcurves]).encode()).hexdigest() for a in bpy.data.actions}
def body_regions(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 points=np.array([e.matrix_world@v.co for v in m.vertices]);polys=[]
 for p in m.polygons:
  if p.material_index!=1:polys.append((p.material_index,[list(points[i]) for i in p.vertices]))
 polys.sort();tris=[t.vertices[:] for t in m.loop_triangles if m.polygons[t.polygon_index].material_index==1]
 r=dict(nongold_polys=polys,vertices=len(m.vertices),coat_faces=sum(p.material_index==1 for p in m.polygons),uv_finite=all(np.isfinite(d.uv[:]).all() for u in m.uv_layers for d in u.data))
 tree=BVHTree.FromPolygons(points.tolist(),tris,all_triangles=True)
 r['coat_armor_intersections']=len(tree.overlap(gk.world_bvh(bpy.data.objects['Lord_R14_Lamellar_Torso'])))
 e.to_mesh_clear();return r
def sample():
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s=bpy.context.scene;rows=[]
 for f in range(109):
  s.frame_set(f);bpy.context.view_layer.update()
  rows.append(dict(frame=f,body=body_regions(bpy.data.objects['Male_Peasant_Body']),pose={p.name:[list(r) for r in p.matrix_basis] for p in rig.pose.bones},weapon=[list(r) for r in bpy.data.objects['Lord_Drawn_Spathion'].matrix_world]))
 return rows
bpy.ops.wm.open_mainfile(filepath=meta['source']);original_motion=motion();source_rows=sample()
bpy.ops.wm.open_mainfile(filepath=meta['candidate']);assert original_motion==motion()
candidate_rows=sample();errors=[];nongold_mismatch=[];surface_error=0.
def compare_polygons(first,second):
 # Quantized-coordinate equality gives false failures when a float32 point
 # crosses a rounding boundary. Match each real polygon once and measure the
 # actual corner distances instead; do not relax the protected surface scope.
 assert len(first)==len(second),(len(first),len(second))
 tree=KDTree(len(second));used=set();maximum=0.
 for i,(mat,pts) in enumerate(second):tree.insert(tuple(np.mean(pts,axis=0)),i)
 tree.balance()
 for mat,pts in first:
  A=np.array(pts);options=[]
  for center,i,d in tree.find_range(tuple(A.mean(axis=0)),.00002):
   other,B=second[i]
   if i in used or mat!=other or len(pts)!=len(B):continue
   distances=np.linalg.norm(A[:,None,:]-np.array(B)[None,:,:],axis=2)
   error=float(max(distances.min(axis=0).max(),distances.min(axis=1).max()))
   options.append((error,i))
  assert options,'No corresponding protected body polygon'
  error,i=min(options);assert error<.000002,error
  maximum=max(maximum,error);used.add(i)
 assert len(used)==len(second)
 return maximum
for a,b in zip(source_rows,candidate_rows):
 assert a['pose']==b['pose'] and a['weapon']==b['weapon'],('Motion changed',a['frame'])
 surface_error=max(surface_error,compare_polygons(a['body']['nongold_polys'],b['body']['nongold_polys']))
 assert b['body']['uv_finite']
assert not nongold_mismatch,nongold_mismatch
report=dict(candidate_sha256=sha(meta['candidate']),source_sha256=sha(meta['source']),all_30_actions_identical=True,all_109_integer_rig_poses_and_weapon_transforms_identical=True,
            nongold_body_polygons_preserved_within_2e_6_m=True,noncoat_max_surface_error_m=surface_error,uv_finite=True,
            samples=[dict(frame=a['frame'],old_vertices=a['body']['vertices'],new_vertices=b['body']['vertices'],old_coat_faces=a['body']['coat_faces'],new_coat_faces=b['body']['coat_faces'],new_coat_armor_pairs=b['body']['coat_armor_intersections']) for a,b in zip(source_rows,candidate_rows)],
            author_review='pending',scope='Fixed topology and original motion/noncoat surface preservation; crossing pairs are diagnostics, not automatic visual approval.')
(ROOT/'reopened_audit.json').write_text(json.dumps(report,indent=2));assert sha(meta['source'])==meta['source_sha256']
print('## stable jacket reopened',len(report['samples']),'poses; coat crossing maximum',max(r['new_coat_armor_pairs'] for r in report['samples']),flush=True)
