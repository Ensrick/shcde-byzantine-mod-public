"""Inventory frozen Mameluke, corrected Cataphract and original shield."""
import bpy, sys, json, hashlib, importlib.util
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2];MAIN=R.parent/'shcde-byzantine-mod'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={};(H/'_work').mkdir(exist_ok=True)
src=json.loads((H.parent/'design_r15/manifest.json').read_text());p=Path(src['candidate']);assert sha(p)==src['candidate_sha256']
def inventory(p):
 bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
 bones={n:{'rest':list(map(list,rig.data.bones[n].matrix_local)),'basis':list(map(list,rig.pose.bones[n].matrix_basis)),'pose':list(map(list,rig.pose.bones[n].matrix)),'head':list(rig.pose.bones[n].head),'tail':list(rig.pose.bones[n].tail)} for n in ['upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r']}
 mesh={'verts':len(hand.data.vertices),'faces':len(hand.data.polygons),'matrix_world':list(map(list,hand.matrix_world)),'groups':[g.name for g in hand.vertex_groups],'modifiers':[{ 'name':m.name,'type':m.type,'group':getattr(m,'vertex_group',None),'invert':getattr(m,'invert_vertex_group',None),'preserve_volume':getattr(m,'use_deform_preserve_volume',None)} for m in hand.modifiers]}
 return {'scene':str(p),'sha256':sha(p),'bones':bones,'hand_mesh':mesh,'shields':[{'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'world':list(map(list,o.matrix_world)),'dimensions':list(o.dimensions),'hide':o.hide_render,'materials':[s.material.name if s.material else None for s in o.material_slots]} for o in bpy.context.scene.objects if any(t in o.name.lower() for t in ['shield','variant_board','variant_paint'])]}
report['mameluke']=inventory(p)
cat=MAIN/'art/cataphract/review/shield_carry_r35/_work/cataphract_shield_carry_r35.blend'
assert sha(cat)=='ad8fea9b10ee272deee4b44889650c8aa7be512336cf2b72b510aa8e5544a6cc';report['cataphract']=inventory(cat)
bpy.ops.wm.read_factory_settings(use_empty=True)
spec=importlib.util.spec_from_file_location('original_shield_loader',H.parent/'asset_review_r1/preview_assets.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
rec=next(r for r in loader.ROWS if r['id']=='S2');assert sha(Path(rec['download']))==rec['sha256'];path,fixes,missing=loader.load(rec);assert not missing,missing
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
report['shield']={'source':str(path),'sha256':sha(path),'fixes':fixes,'missing':missing,'objects':[{'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'world':list(map(list,o.matrix_world)),'bounds':[list(o.matrix_world@Vector(c)) for c in o.bound_box],'materials':[s.material.name if s.material else None for s in o.material_slots]} for o in meshes]}
for im in bpy.data.images:
 if im.source=='FILE' and im.has_data:im.pack()
bpy.context.preferences.filepaths.save_version=0;dest=H/'_work/Original_S2_Packed_Shield.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
report['shield']['prepared']=str(dest);report['shield']['prepared_sha256']=sha(dest)
(H/'probe.json').write_text(json.dumps(report,indent=2));print('## probe completed',report['shield'],flush=True)
