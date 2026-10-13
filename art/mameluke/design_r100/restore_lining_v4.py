"""Restore the source CC0 forearm surface hidden by its glove-only Mask.
Original hand/fingers remain untouched; no invented wrist or finger geometry.
"""
from pathlib import Path
import sys,json,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_layers as c
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256']
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r100/Mameluke_R100_Cuff_Fit_With_Original_Wrist_Lining_v4.blend');assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
protected=c.a.snapshot();original=bpy.data.objects[c.common.HAND]
mask=next(m for m in original.modifiers if m.type=='MASK');mask_state=(mask.show_viewport,mask.show_render)
assert mask_state==(True,True)
assert 'R100_TEMP_RAW_ID' not in original.data.attributes
attribute=original.data.attributes.new('R100_TEMP_RAW_ID','INT','POINT');attribute.data.foreach_set('value',np.arange(len(original.data.vertices),dtype=np.int32));original.data.update();bpy.context.view_layer.update()
e=original.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
try:
 kept=np.empty(len(me.vertices),np.int32);me.attributes['R100_TEMP_RAW_ID'].data.foreach_get('value',kept);kept=set(int(i) for i in kept)
finally:e.to_mesh_clear();original.data.attributes.remove(attribute);original.data.update()
mask.show_viewport=False;bpy.context.view_layer.update();world=c.a.surface(original)
assert len(world)==len(original.data.vertices)
t,radial=c.inside(world);names={g.index:g.name for g in original.vertex_groups}
right_groups={'lowerarm_r','hand_r'}|{b.name for b in bpy.data.objects[c.a.ACTOR].pose.bones['hand_r'].children_recursive}
allowed={v.index for v in original.data.vertices if c.common.weights(v,names,right_groups)>.65 and -.16<t[v.index]<.09 and radial[v.index]<.12}
wrist_region={i for i in allowed if t[i]<.035 and radial[i]<.09}
polys=[p for p in original.data.polygons if all(i in allowed for i in p.vertices) and any(i in wrist_region for i in p.vertices) and not all(i in kept for i in p.vertices)]
assert len(polys)>8,('Real hidden wrist lining must exist',len(polys))
ids=sorted({i for p in polys for i in p.vertices});lookup={i:j for j,i in enumerate(ids)}
reference=[]
for f in np.arange(1,145.1,4):
 c.a.frame(float(f));reference.append((float(f),c.a.surface(original)[ids].copy()))
c.a.frame(1);mask.show_viewport=mask_state[0];mask.show_render=mask_state[1];bpy.context.view_layer.update()
visible_glove=[p for p in original.data.polygons if all(i in kept for i in p.vertices) and any(i in allowed for i in p.vertices)]
assert visible_glove
target=min(visible_glove,key=lambda p:float(np.linalg.norm(world[list(p.vertices)].mean(0)-c.axis()[0])))
uv_layer=original.data.uv_layers.active;assert uv_layer
uv=uv_layer.data[target.loop_start].uv.copy();material=original.data.materials[target.material_index]
mesh=bpy.data.meshes.new('R100 original CC0 wrist lining surface')
mesh.from_pydata([original.data.vertices[i].co[:] for i in ids],[],[[lookup[i] for i in p.vertices] for p in polys]);mesh.materials.append(material)
layer=mesh.uv_layers.new(name=uv_layer.name)
for l in layer.data:l.uv=uv
lining=original.copy();lining.data=mesh;lining.name='Mameluke_R100_Original_CC0_Wrist_Lining';bpy.context.collection.objects.link(lining)
for m in list(lining.modifiers):
 if m.type=='MASK':lining.modifiers.remove(m)
assert len(lining.vertex_groups)==0, 'New mesh has an unexpected skin group table'
for source_group in original.vertex_groups:lining.vertex_groups.new(name=source_group.name)
assert [g.name for g in lining.vertex_groups]==[g.name for g in original.vertex_groups]
for new,old in enumerate(ids):
 for w in original.data.vertices[old].groups:lining.vertex_groups[w.group].add([new],w.weight,'REPLACE')
for p in mesh.polygons:p.use_smooth=True
lining.hide_render=False;lining['anatomy_role']='Original CC0 right wrist/short forearm lining; closes glove-only Mask seam';lining['source_original_raw_ids']=ids
counts=c.a.verify_protected(protected)
def check():
 rows=[]
 for f,expected in reference:
  c.a.frame(f);actual=c.a.surface(lining);error=c.a.err(actual,expected);assert error<2e-5,('Restored lining must follow original source forearm exactly',f,error)
  row=c.contact();assert row['crossing_pairs']==0;row['original_forearm_surface_error_m']=error;rows.append(row)
 return rows
checks=check();c.a.frame(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=c.a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));lining=bpy.data.objects['Mameluke_R100_Original_CC0_Wrist_Lining'];reopened=check();c.a.verify_protected(protected)
assert c.a.g.sha(S['scene'])==S['scene_sha256'] and c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
report={'scene':str(out),'scene_sha256':digest,'source_scene_sha256':S['scene_sha256'],'original_rejected_source_sha256':c.S['scene_sha256'],'new_mesh':lining.name,'original_cc0_raw_vertex_ids':ids,'vertices':len(ids),'polygons':len(polys),'original_all_data_unchanged':counts,'geometry_source':'Exact existing CC0 wrist/lower-forearm surface from the gloved source body, previously suppressed by its original Mask. No original hand/finger vertices or bone poses edited. New separate clothing lining reuses the existing glove material/palette UV; no material graph changes.','checks':checks,'reopened_checks':reopened,'surface_check_phases':len(checks),'cuff_geometry_remains_v1_verified_at289_half_phases':True,'author_review':'pending','installed':False}
(H/'lining_v4_scene_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## restored original wrist lining',len(ids),len(polys),len(checks),len(reopened),flush=True)
