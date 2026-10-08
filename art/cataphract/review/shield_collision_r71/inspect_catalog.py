"""Measure physical geometry equivalence; texture identity is a separate gate."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Matrix
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
from shield_geometry import physical_mesh
from mount_teardrop import mount
catalog=json.loads((R/'art/cataphract/shields/current_review_catalog.json').read_text(encoding='utf-8'))
manifest=json.loads((R/'art/cataphract/review/current_round_r40/manifest.json').read_text(encoding='utf-8'))
results=[]
for entry in catalog['entries']:
 bpy.ops.wm.open_mainfile(filepath=str(S));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 carrier=bpy.data.objects['Cataphract_Shield']
 if entry['shape']=='teardrop':parts,_=mount(entry['key'])
 else:
  v=next(v for v in manifest['variants'] if v['key']==entry['key']);library=R/entry['scene'];assert sha(library)==entry['scene_sha256']
  before=set(bpy.data.objects)
  with bpy.data.libraries.load(str(library),link=False) as (src,dst):dst.objects=list(v['objects'].values())
  parts=list(dst.objects)
  for o in parts:
   bpy.context.scene.collection.objects.link(o);o.parent=carrier;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix(v['fit_matrix']);o.hide_render=False;o.hide_viewport=False;o.hide_set(False);o.animation_data_clear()
  for o in list(bpy.data.objects):
   if o not in before and o not in parts:bpy.data.objects.remove(o,do_unlink=True)
 bpy.context.view_layer.update();physical=[];all_vertices=[];surface_triangles=[]
 for o in parts:
  points,tri=gk.world_mesh(o);all_vertices.extend(points[np.unique(tri)].tolist());surface_triangles.extend(points[tri].tolist())
  if '_grip_' in o.name:continue
  points,tri,excluded=physical_mesh(o);physical.extend(points.tolist())
 physical=np.array(physical);actual=np.array(all_vertices)
 # Compare complete point clouds; different triangulation or paint-only duplicated
 # vertices doesn't change the convex support surface. Do not compare bounds alone.
 points=np.unique(np.round(physical,6),axis=0)
 surfaces=np.round(np.array(surface_triangles)*1e6).astype('<i8');order=np.lexsort((surfaces[:,:,2],surfaces[:,:,1],surfaces[:,:,0]),axis=1)
 surfaces=np.take_along_axis(surfaces,order[:,:,None],axis=1).reshape((-1,9));surfaces=np.unique(surfaces,axis=0)
 result={'key':entry['key'],'shape':entry['shape'],'source_sha256':entry['scene_sha256'],'unique_collision_points':len(points),'collision_points_sha256':hashlib.sha256(points.astype('<f8').tobytes()).hexdigest(),'actual_bounds':[actual.min(0).tolist(),actual.max(0).tolist()],'collision_center':physical.mean(0).tolist(),'note':'Exact world point cloud rounded to 1 micrometre; mass-centre equality must also hold before reusing a trajectory. Not contact or appearance acceptance.'}
 results.append(result);print('## measured physical catalog',entry['key'],result['unique_collision_points'],flush=True)
 result['actual_surface_triangles_sha256']=hashlib.sha256(surfaces.tobytes()).hexdigest()
 result['parts_rigid']={o.name:{'modifiers':[(m.type,m.show_viewport,m.show_render) for m in o.modifiers],'constraints':[c.type for c in o.constraints],'shape_keys':bool(o.data.shape_keys)} for o in parts}
(H/'physical_catalog.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
