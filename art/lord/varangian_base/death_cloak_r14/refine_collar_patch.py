"""Add native simulation samples to a collar patch; never modify a solved frame."""
import bpy,bmesh,numpy as np,json,hashlib
from pathlib import Path
def refine_patch(cloth):
 assert len(cloth.data.vertices)==2580
 keys=cloth.data.shape_keys.key_blocks
 before={key.name:np.array([tuple(v.co) for v in key.data],dtype=np.float32) for key in keys}
 rest=before['Fixed connected fabric rest']
 # Frozen observed raw180 contact triangle, expanded by2 edge rings so the
 # collision sampling change is a patch rather than one arbitrary triangle.
 seed={1413,1462,1463};region=set(seed)
 for _ in range(2):
  current=set(region)
  for edge in cloth.data.edges:
   if set(edge.vertices)&current:region.update(edge.vertices)
 faces=[p for p in cloth.data.polygons if set(p.vertices)&region]
 selected_edges={tuple(sorted((a,b))) for p in faces for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]])}
 bm=bmesh.new();bm.from_mesh(cloth.data);bm.verts.ensure_lookup_table();bm.verts.index_update()
 edges=[e for e in bm.edges if tuple(sorted(v.index for v in e.verts)) in selected_edges]
 assert 10<len(edges)<400
 bmesh.ops.subdivide_edges(bm,edges=edges,cuts=2,use_grid_fill=True)
 bm.to_mesh(cloth.data);bm.free();cloth.data.update()
 assert len(cloth.data.vertices)>2580
 for name,points in before.items():
  now=np.array([tuple(v.co) for v in keys[name].data],dtype=np.float32)
  assert np.array_equal(now[:2580],points),name
 cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
 group=cloth.vertex_groups[cl.settings.vertex_group_mass]
 # Original120 attachments are exact. Extra vertices remain genuinely free;
 # interpolated donor weights must not create unsafe new nominal attachments.
 added=list(range(2580,len(cloth.data.vertices)));group.remove(added)
 pins={v.index:x.weight for v in cloth.data.vertices for x in v.groups if x.group==group.index and x.weight>0}
 assert len(pins)==120 and all(abs(w-.999)<1e-7 for w in pins.values())
 assert [m.name for m in cloth.data.materials]
 return dict(original_vertices=2580,physical_vertices=len(cloth.data.vertices),added_free_vertices=len(added),
  seed_vertices=sorted(seed),expanded_region_vertices=sorted(region),subdivided_edges=len(edges),cuts=2,
  original444_target_and_rest_keys_exact=True,original120_goals_exact=True,new_goal_weights_zero=True,
  local_mesh_sha256=hashlib.sha256(np.array([tuple(v.co) for v in cloth.data.vertices],dtype=np.float32).tobytes()).hexdigest(),
  scope='Initial physical3D collar patch only: extra free collision samples. Original vertex/key coordinates and nominal120 supports remain exact; no native output editing. UVs/materials interpolate on copied cloth, original source archive untouched.')
