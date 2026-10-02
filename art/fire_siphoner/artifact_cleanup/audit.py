"""Fresh reopen: exact retained armor, all other meshes, all actions/materials preserved."""
import bpy,sys,json,ast,hashlib
import numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent;OUT=HERE/'r1'
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
nodes=ast.parse((UNIT/'carry_candidate/audit_r2.py').read_text()).body
exec(compile(ast.Module(body=[n for n in nodes if isinstance(n,ast.FunctionDef) and n.name in ('material','capture')],type_ignores=[]),'<fingerprints>','exec'))
r=json.loads((OUT/'receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();name=r['changed_object']
def attrs(me):
 out={}
 for a in me.attributes:
  if a.name.startswith('.') or a.name in ('position','FS_Cleanup_Source_Vertex','FS_Cleanup_Source_Face'):continue
  if not len(a.data):out[a.name]=(a.domain,[]);continue
  field=next((k for k in ('value','vector','color') if hasattr(a.data[0],k)),None);assert field is not None,(a.name,a.data_type)
  values=[]
  for d in a.data:
   v=getattr(d,field);values.append(tuple(v) if hasattr(v,'__len__') else v)
  out[a.name]=(a.domain,values)
 return out
def armor():
 o=bpy.data.objects[name];m=o.data
 assert m.shape_keys is None
 return {'vertices':[(tuple(v.co),[(g.group,g.weight) for g in v.groups]) for v in m.vertices],
 'faces':[(tuple(f.vertices),f.material_index,{uv.name:[tuple(uv.data[i].uv) for i in f.loop_indices] for uv in m.uv_layers}) for f in m.polygons],
 'edges':[tuple(e.vertices) for e in m.edges], 'loops':[list(f.loop_indices) for f in m.polygons],
 'smooth':[f.use_smooth for f in m.polygons], 'custom_normals':m.has_custom_normals,
 'normals':[tuple(n.vector) for n in m.corner_normals],
 'groups':[g.name for g in o.vertex_groups],'materials':[material(x) for x in m.materials],'attributes':attrs(m)}
def snapshot():
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 return {'assets':capture(),'materials':{m.name:material(m) for m in bpy.data.materials},'images':{i.name:[sha256(p.packed_file.data).hexdigest() for p in i.packed_files] for i in bpy.data.images},'bind':{b.name:tuple(v for row in b.matrix_local for v in row) for b in rig.data.bones},'pose':{b.name:tuple(v for row in b.matrix_basis for v in row) for b in rig.pose.bones},'objects':{o.name:(o.parent.name if o.parent else None,o.parent_type,o.parent_bone,tuple(v for row in o.matrix_basis for v in row),tuple(v for row in o.matrix_parent_inverse for v in row),o.hide_render,[(m.name,m.type,m.show_render,m.show_viewport,getattr(m,'vertex_group',None),getattr(m,'invert_vertex_group',None),getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers]) for o in bpy.data.objects}}
sha256=hashlib.sha256
bpy.ops.wm.open_mainfile(filepath=r['source']);base=snapshot();old=armor()
bpy.ops.wm.open_mainfile(filepath=r['candidate']);final=snapshot();new=armor();m=bpy.data.objects[name].data
vids=[d.value-1 for d in m.attributes['FS_Cleanup_Source_Vertex'].data];fids=[d.value-1 for d in m.attributes['FS_Cleanup_Source_Face'].data]
assert set(vids)==set(range(len(old['vertices'])))-set(r['selection']['removed_vertices'])
assert set(fids)==set(range(len(old['faces'])))-set(r['selection']['removed_faces'])
assert all(v==old['vertices'][vids[i]] for i,v in enumerate(new['vertices']))
assert old['groups']==new['groups'] and old['materials']==new['materials']
for i,f in enumerate(new['faces']):
 ids,mat,uv=f;assert (tuple(vids[v] for v in ids),mat,uv)==old['faces'][fids[i]],i
cornerids=[j for f in fids for j in old['loops'][f]]
edge_lookup={tuple(sorted(e)):i for i,e in enumerate(old['edges'])};edgeids=[edge_lookup[tuple(sorted(vids[v] for v in e))] for e in new['edges']]
assert new['smooth']==[old['smooth'][i] for i in fids] and old['custom_normals']==new['custom_normals']
normal_error=max(max(abs(a-b) for a,b in zip(n,old['normals'][i])) for n,i in zip(new['normals'],cornerids));assert normal_error<1e-6,normal_error
assert old['attributes'].keys()==new['attributes'].keys()
for k,(domain,values) in old['attributes'].items():
 assert new['attributes'][k][0]==domain
 index={'POINT':vids,'FACE':fids,'CORNER':cornerids,'EDGE':edgeids}.get(domain);assert index is not None,(k,domain)
 assert new['attributes'][k][1]==[values[i] for i in index],k
assert set(base['assets'][0])==set(final['assets'][0])
assert all(v==final['assets'][0][k] for k,v in base['assets'][0].items() if k!=name)
assert base['assets'][1]==final['assets'][1]
assert all(base[k]==final[k] for k in ('materials','images','bind','pose','objects'))
assert sha(r['source'])==r['source_sha256'] and sha(r['candidate'])==r['candidate_sha256'] and sha(HERE/'build.py')==r['builder_sha256']
report={'removed_armor_vertices':len(r['selection']['removed_vertices']),'removed_armor_faces':len(r['selection']['removed_faces']),'retained_armor_vertices_exact':len(vids),'retained_armor_faces_uvs_weights_and_attributes_exact':len(fids),'retained_armor_corner_normals_max_error':normal_error,'other_meshes_exact':len(base['assets'][0])-1,'actions_exact':len(base['assets'][1]),'materials_exact':len(base['materials']),'packed_images_exact':sum(bool(x) for x in base['images'].values()),'rig_bind_saved_pose_object_transforms_and_visibility_preserved':True,'siphon_geometry_and_all_animation_keys_unchanged':True,'scope':'Two donor-armor fittings removed only. This audit verifies preservation, not new animation/contact quality.'}
(OUT/'fresh_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('CLEANUP AUDIT PASS',json.dumps(report),flush=True)
