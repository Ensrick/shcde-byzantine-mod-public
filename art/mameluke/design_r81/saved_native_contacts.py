"""Saved actual shield/chest/horse and armor/lower-leg crossing samples."""
from pathlib import Path
import json,sys,ast
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import walk as a
S=json.loads((H/'hind_native_walk.json').read_text());assert a.sha(S['scene'])==S['scene_sha256']
# Reuse exact existing actual-visible shield checker functions, not its job.
text=(H.parent/'design_r80/shield_check.py').read_text();nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)};env=dict(globals());exec(compile('\n\n'.join(ast.get_source_segment(text,nodes[n]) for n in ['core','sample']),str(H.parent/'design_r80/shield_check.py'),'exec'),env)
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;rows=[]
def legs():
 o=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 try:
  me.calc_loop_triangles();names={g.index:g.name for g in o.vertex_groups};v=np.array([ev.matrix_world@z.co for z in me.vertices]);selected={z.index for z in me.vertices if sum(g.weight for g in z.groups if any(k in names.get(g.group,'') for k in ['LowerLeg','FF','UpperLeg','BackLeg']))>.9 and v[z.index,2]<.75};t=np.array([list(tr.vertices) for tr in me.loop_triangles if all(j in selected for j in tr.vertices)],dtype=np.int32);assert len(t)>100,'empty lower-leg selection';return v,t
 finally:ev.to_mesh_clear()
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();r=dict(phase=float(phase),shield=env['sample'](),armor_vs_lower_legs={});q,u=legs();tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True)
 for n in ['Cataphract_R6_Front_Quarter_Armor','Mameluke_R81d_R50_Physics_Cataphract_R7_Hind_Quarter_Armor']:
  o=bpy.data.objects[n];assert not o.hide_render;v,t=a.old.bulk_surface.surface(o);v=np.array(v);t=np.array(t,dtype=np.int32);pairs=tree.overlap(BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True));r['armor_vs_lower_legs'][n]=dict(armor_triangles=len(t),leg_triangles=len(u),surface_crossings=a.old.crossing_pairs(q,u,v,t,pairs))
 r['failed']=any(z['surface_crossings'] for z in list(r['shield'].values())+list(r['armor_vs_lower_legs'].values()));rows.append(r)
 if phase%4==0:print('## actual saved walking equipment contacts',phase,'fail',r['failed'],flush=True)
(H/'native_walk_contacts.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],checks=rows,failed=[r for r in rows if r['failed']],scope='65 saved whole/half-phase actual shield vs visible >90percent torso-weighted chest and full horse; front/hind armor vs >90percent leg-weighted horse surface below .75m. Surface intersections, not containment/continuous/general cloth proof. Original hand/handle contact not excluded from native grip check, but shield-core test treats limbs separately.',author_review='pending',installed=False),indent=2));assert not any(r['failed'] for r in rows),[r for r in rows if r['failed']];print('## saved whole walking gear checks complete',flush=True)
