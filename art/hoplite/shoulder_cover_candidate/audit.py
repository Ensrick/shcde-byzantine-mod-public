"""Saved model preservation and sampled shoulder attachment/contact diagnostics."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
import bmesh
sys.path.insert(0,str(HERE.parent/'sprites'))
import render_sprites as rs
m=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==m['candidate_sha256']
assert sha(m['source'])==m['source_sha256']
protected=[o for o in bpy.data.objects if o.name not in set(NEW)|{BUCKLE}]
assert beard_variant.protected_digest(protected)==m['protected_object_sha256']
obj=bpy.data.objects[BUCKLE]
with bpy.data.libraries.load(m['source'],link=False) as (src,dst):dst.objects=[BUCKLE]
old=dst.objects[0]
assert len(obj.data.vertices)==len(old.data.vertices)==88 and len(obj.data.polygons)==len(old.data.polygons)==86
assert [list(f.vertices) for f in obj.data.polygons]==[list(f.vertices) for f in old.data.polygons]
assert [[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices]==[[(g.group,g.weight) for g in v.groups] for v in old.data.vertices]
assert [g.name for g in obj.vertex_groups]==[g.name for g in old.vertex_groups]
assert tuple(obj.matrix_basis)==tuple(old.matrix_basis)
assert all(tuple(obj.data.vertices[i].co)==tuple(old.data.vertices[i].co) for i in range(80,88))
for a,b in zip(obj.data.materials,old.data.materials):
 assert [n.bl_idname for n in a.node_tree.nodes]==[n.bl_idname for n in b.node_tree.nodes]
 for n in a.node_tree.nodes:
  if n.type=='BSDF_PRINCIPLED':
   orig=next(x for x in b.node_tree.nodes if x.name==n.name)
   assert tuple(n.inputs['Base Color'].default_value)==tuple(orig.inputs['Base Color'].default_value)
   assert n.inputs['Metallic'].default_value==orig.inputs['Metallic'].default_value and n.inputs['Roughness'].default_value==orig.inputs['Roughness'].default_value
for i in range(80):assert i in m['buckle']['changed_frame_vertex_ids']
bpy.data.objects.remove(old,do_unlink=True)
report={'candidate_sha256':m['candidate_sha256'],'protected_other_objects_and_rig_pose_exact':True,'buckle_frame_only_80_vertices_modified_pin_pose_weights_materials_preserved':True,'shoulders':{},'samples':[]}
rig=bpy.data.objects[b1.RIG]
for rec in m['shoulders']:
 o=bpy.data.objects[rec['object']];assert len(o.data.vertices)==594 and len(o.data.polygons)==592
 bm=bmesh.new();bm.from_mesh(o.data);assert all(len(e.link_faces)==2 for e in bm.edges);assert bm.calc_volume(signed=True)>0;bm.free()
 assert [s.material.name for s in o.material_slots]==[s.material.name for s in bpy.data.objects['Byzantine_Quilted_Cuirass'].material_slots]
 for v in o.data.vertices:
  bone_weights=[g.weight for g in v.groups if o.vertex_groups[g.group].name in rig.data.bones]
  assert 1<=len(bone_weights)<=4 and abs(sum(bone_weights)-1)<1e-6
 report['shoulders'][o.name]={'vertices':594,'faces':592,'closed_manifold':True,'source_materials':'Original armor_leather / armor_edge','support_faces':{n:sum(r['object']==n for r in rec['support']) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass']}}
for label,r in m['actions'].items():assert sha(r['candidate'])==r['candidate_sha256']
ctx=b1.Ctx();saved=b1.capture(rig);fingerprints=beard_variant.protected_digest(list(bpy.data.objects))
contact_names=['Male_Peasant_Body','Male_Peasant_Arms','Byzantine_Fitted_Helmet']+[n for n in rs.SHIELD_PARTS if n in bpy.data.objects]
for label in ['run','walk','rest']:
 r=m['actions'][label];poses,_,meta=rs.load_block({'blocks':{'clip':{'source':r['render_source'],'action':r['action']}}},'clip')
 keys=sorted(poses);rows=meta.get('objects_armature_space_4x4_row_major') or {};propsrows=meta.get('props_armature_space_4x4_row_major') or {};mats={}
 for key,o in [('shield',ctx.props[b2.SHIELD]),('spear',ctx.props[b2.SPEAR])]:
  seq=rows.get(o.name) or propsrows.get(key)
  if seq:mats[o]=[Matrix([flat[j:j+4] for j in range(0,16,4)]) for flat in seq]
 hook=b2.PhaseObjects(ctx,mats) if mats else None
 for phase in ([20] if label=='rest' else keys):
  index=keys.index(phase)
  for fraction in ([0.] if label=='rest' else [0.,.5]):
   pose=poses[phase] if not fraction else b1.interp([poses[phase],poses[keys[(index+1)%len(keys)]]],.5)
   b1.apply_pose(ctx,pose)
   if hook:hook(index)
   evaluated={n:b1.gk.world_mesh(bpy.data.objects[n]) for n in set(contact_names)|{'Byzantine_Quilted_Cuirass'}}
   trees={n:BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True) for n,(co,tris) in evaluated.items()}
   row={'action':label,'phase':phase+fraction,'shoulders':{}}
   for rec in m['shoulders']:
    o=bpy.data.objects[rec['object']];co,tris=b1.gk.world_mesh(o);tree=BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True)
    assert np.isfinite(co).all()
    gaps=[];endgaps=[]
    for i,ref in enumerate(rec['support']):
     points=evaluated[ref['object']][0];hit=sum((Vector(points[v])*w for v,w in zip(ref['triangle_vertices'],ref['barycentric'])),Vector())
     gaps.append((Vector(co[i])-hit).length)
    for i in rec['endpoint_vertices']:
     nearest=trees['Byzantine_Quilted_Cuirass'].find_nearest(Vector(co[i]));endgaps.append(nearest[3])
    assert max(endgaps)<.006,('Armor anchor detached',o.name,label,phase,max(endgaps))
    midgaps=[trees['Male_Peasant_Body'].find_nearest(Vector(co[r*COLS+c]))[3] for r in range(2,ROWS-2) for c in range(COLS)]
    assert max(midgaps)<.006,('Middle shoulder cloth clearance',o.name,label,phase,max(midgaps))
    row['shoulders'][o.name]={'original_support_reference_distance_min_mm':min(gaps)*1000,'original_support_reference_distance_max_mm':max(gaps)*1000,'fitted_middle_cloth_gap_min_mm':min(midgaps)*1000,'fitted_middle_cloth_gap_max_mm':max(midgaps)*1000,'front_back_armor_gap_max_mm':max(endgaps)*1000,'triangle_pairs':{n:len(tree.overlap(trees[n])) for n in contact_names}}
   report['samples'].append(row)
 if hook:hook.restore()
b1.apply_pose(ctx,saved);assert beard_variant.protected_digest(list(bpy.data.objects))==fingerprints
report['coverage']='65 discrete poses: 16 run/walk plus cyclic halfway, rest20 with keyed shield. New shoulder/support distance and triangle crossings only; not a continuous or all-animation clearance certificate. Author appearance verdict pending.'
(HERE/'audit.json').write_bytes(json.dumps(report,indent=2).encode())
print('## Shoulder audit: protected model exact, rounded buckle pin unchanged, 65 poses',flush=True)
for name in NEW:
 rows=[r['shoulders'][name] for r in report['samples']]
 print(name,'support gap mm',min(r['fitted_middle_cloth_gap_min_mm'] for r in rows),max(r['fitted_middle_cloth_gap_max_mm'] for r in rows),'armor endpoint max mm',max(r['front_back_armor_gap_max_mm'] for r in rows),'max pairs',{n:max(r['triangle_pairs'][n] for r in rows) for n in contact_names},flush=True)
