"""Check fully sewn INPUT polygons before waiting for a simulation bake."""
import bpy,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
meta=json.loads((H/'capture_receipt.json').read_text());source=np.load(W/'capture.npz')
bpy.ops.wm.open_mainfile(filepath=str(W/'Native_Physics_Setup_R53.blend'))
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];ids={g.index for g in horse.vertex_groups if 'Leg' in g.name or 'Shoulder' in g.name or g.name.startswith('FF')}
selected={v.index for v in horse.data.vertices if sum(g.weight for g in v.groups if g.group in ids)>.5}
horse.data.calc_loop_triangles();faces=[tuple(p.vertices) for p in horse.data.loop_triangles if all(i in selected for i in p.vertices)]
out=[]
for name in meta['armor']:
 ob=bpy.data.objects['R50_Physics_'+name];mod=next(m for m in ob.modifiers if m.type=='CLOTH');vg=ob.vertex_groups[mod.settings.vertex_group_mass]
 pins={v.index for v in ob.data.vertices if any(g.group==vg.index and g.weight>.99 for g in v.groups)}
 sewn_faces=[tuple(p.vertices) for p in ob.data.polygons if all(i in pins for i in p.vertices)];assert sewn_faces
 for phase in range(32):
  q=np.array([list(v.co) for v in ob.data.shape_keys.key_blocks[f'Native_Walk_{phase:02d}'].data])
  ht=BVHTree.FromPolygons(source['collider_Horse'][phase].tolist(),faces,all_triangles=True)
  at=BVHTree.FromPolygons(q.tolist(),sewn_faces);pairs=at.overlap(ht)
  out.append({'phase':phase,'surface':name,'fully_sewn_faces':len(sewn_faces),'leg_contacts':len(pairs)})
(H/'sewing_target_audit.json').write_text(json.dumps(out,indent=2));print('## input sewing contacts',sum(x['leg_contacts'] for x in out),flush=True)

assert not any(x["leg_contacts"] for x in out), "Sewn input panels intersect horse leg triangles"
