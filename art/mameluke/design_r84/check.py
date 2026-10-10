"""Actual saved shield versus chest and displayed galloping horse, not hidden raw horse."""
from pathlib import Path
import json,sys,ast
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());assert a.sha(S['scene'])==S['scene_sha256'];assert len(S['reopened_checks'])==65 and not any(r['failed'] for r in S['reopened_checks'])
text=(H.parent/'design_r80/shield_check.py').read_text();nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)};env=dict(globals());exec(compile(ast.get_source_segment(text,nodes['core']),str(H.parent/'design_r80/shield_check.py'),'exec'),env)
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
body_name=next(n for n in S['displayed_horse_surfaces'] if n.endswith('Kenchoo_Body_CC0_Gaits_PROOF'));body=bpy.data.objects[body_name];assert not body.hide_render
rows=[]
for f in np.arange(1,33.5,.5):
 s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28'];v,t=a.old.bulk_surface.surface(shield);v=np.array(v);t=np.array(t,dtype=np.int32);assert len(t)>100
 tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);contacts={}
 for name in ['Mameluke_Dark_Metal_Lamellar_R8',body_name]:
  ob=bpy.data.objects[name];assert not ob.hide_render;q,u=env['core'](ob) if name!=body_name else a.old.bulk_surface.surface(ob);q=np.array(q);u=np.array(u,dtype=np.int32);assert len(u)>50
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));contacts[name]=dict(triangles=len(u),surface_crossings=a.old.crossing_pairs(v,t,q,u,pairs))
 row=dict(frame=float(f),shield=contacts,failed=any(z['surface_crossings'] for z in contacts.values()));rows.append(row)
 if f%4==1:print('## actual saved gallop shield/chest/displayed horse',f,row['failed'],flush=True)
(H/'saved_contacts.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],checks=rows,failed=[r for r in rows if r['failed']],scope='65 whole/half actual saved shield versus >90% weighted visible torso core and full visible native baked gallop horse. The original hidden raw horse is NOT the rendered body. Saber vs all visible equipped geometry/floor/grip and exact unchanged entire horse/cloth/tack surfaces are checked independently in scene_receipt. Finite intersections, not continuous/containment or new horse/armor clearance certificate. Original approved gallop rear wrap seam retained.',author_review='pending',installed=False),indent=2));assert not any(r['failed'] for r in rows)
assert a.sha(S['scene'])==S['scene_sha256'];print('## saved shield and actual visible horse pass; native file unchanged',flush=True)
