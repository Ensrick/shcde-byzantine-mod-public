"""Fresh saved candidate target contacts; same actual leg selection/crossing rule as failed R81."""
from pathlib import Path
import sys,json,ast,hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());assert a.sha(S['scene'])==S['scene_sha256']
env=dict(globals())
for path,functions in [(H.parent/'design_r80/shield_check.py',['core','sample']),(H.parent/'design_r81/saved_contacts.py',['legs'])]:
 text=path.read_text();nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)};exec(compile('\n\n'.join(ast.get_source_segment(text,nodes[n]) for n in functions),str(path),'exec'),env)
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;rows=[]
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();r=dict(phase=float(phase),shield=env['sample'](),armor_vs_lower_legs={});q,u=env['legs']();tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True)
 for n in S['new_display_objects']+[n for n in ['Cataphract_R15_Split_Front_Leather_Hem','Cataphract_R15_Open_Front_Seam_Leather'] if not bpy.data.objects[n].hide_render]:
  ob=bpy.data.objects[n];assert not ob.hide_render;v,t=a.old.bulk_surface.surface(ob);v=np.array(v);t=np.array(t,dtype=np.int32);assert len(t)>100
  pairs=tree.overlap(BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True));r['armor_vs_lower_legs'][n]=dict(armor_triangles=len(t),leg_triangles=len(u),surface_crossings=a.old.crossing_pairs(q,u,v,t,pairs))
 r['failed']=any(z['surface_crossings'] for z in list(r['shield'].values())+list(r['armor_vs_lower_legs'].values()));rows.append(r)
 if phase%4==0:print('## actual target contacts',phase,'failed',r['failed'],{n:z['surface_crossings'] for n,z in r['armor_vs_lower_legs'].items()},flush=True)
seams={}
for n in S['new_display_objects']:
 s.frame_set(1);bpy.context.view_layer.update();first=np.array(a.old.bulk_surface.surface(bpy.data.objects[n])[0]);s.frame_set(33);bpy.context.view_layer.update();last=np.array(a.old.bulk_surface.surface(bpy.data.objects[n])[0]);seams[n]=float(abs(first-last).max());assert seams[n]<2e-5,('loop seam',n,seams[n])
report=dict(scene_sha256=S['scene_sha256'],checks=rows,failed=[r for r in rows if r['failed']],loop_seams_m=seams,baseline_failed_samples=65,scope='Same65 whole/half-phase actual weighted-leg triangle intersections as R81; displayed front/rear native cloth and sewn trim, any leftover raw front trims, and actual shield tested. Not continuous contact/containment proof.',author_review='pending',installed=False)
(H/'saved_contacts.json').write_text(json.dumps(report,indent=2));assert not report['failed'],'target contacts failed; preserve candidate for diagnosis'
for n,v in S['protected_meshes'].items():assert a.old.c.mesh_hash(bpy.data.objects[n])==v,('saved original mesh changed',n)
for n,v in S['protected_materials'].items():assert a.old.c.material_hash(bpy.data.materials[n])==v,('saved material changed',n)
for n,v in S['protected_actions_sha256'].items():
 assert __import__('hashlib').sha256(json.dumps(a.ac_sig(bpy.data.actions[n]),separators=(',',':')).encode()).hexdigest()==v,('saved original action changed',n)
(H/'saved_preservation.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],meshes=len(S['protected_meshes']),materials=len(S['protected_materials']),actions=len(S['protected_actions_sha256']),protected=True),indent=2))
print('## saved actual target contact and original preservation pass',flush=True)
