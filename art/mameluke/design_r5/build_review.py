"""Remove the identified diagonal shoulder belt, front and back; retain R4 sash."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source_manifest=json.loads((HERE.parent/'design_r4/sash_manifest.json').read_text())
source=Path(source_manifest['candidate']);assert sha(source)==source_manifest['candidate_sha256']
assert source_manifest['candidate_sha256']=='c81f9fcfa950e7ef6666fc6e88e896bf713f01bbc293ac6889bfe9499ac2c71f'
print('## load frozen R4 sash scene',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
def geometry(o):
    return {'co':[v.co[:] for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
            'uvs':{l.name:[x.uv[:] for x in l.data] for l in o.data.uv_layers},
            'weights':[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices]}
def poses():
    return {o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones}
            for o in bpy.data.objects if o.type=='ARMATURE'}
original=bpy.data.objects['Mameluke_Original_Lamellar_Leather_R3']
original_geometry=geometry(original);old_pose=poses()
wrap=bpy.data.objects[source_manifest['active_wrap']];wrap_geometry=geometry(wrap)
selection=json.loads((HERE.parent/'design_r4/selection.json').read_text());belt=set(selection['vertices'])
assert len(belt)==419
faces=[p.index for p in original.data.polygons if set(p.vertices)<=belt]
assert len(faces)==534==selection['selected_faces']
before=original.evaluated_get(bpy.context.evaluated_depsgraph_get());before_faces=len(before.data.polygons)
armor=original.copy();armor.data=original.data.copy();armor.name='Mameluke_Lamellar_Without_Diagonal_Belt_R5'
bpy.context.scene.collection.objects.link(armor);armor.hide_render=False;armor.hide_set(False)
keep=armor.vertex_groups.new(name='Keep_Armor_Without_Front_Back_Diagonal_Belt_R5')
keep.add([v.index for v in armor.data.vertices if v.index not in belt],1,'REPLACE')
mask=armor.modifiers.new('Remove_Front_Back_Shoulder_Belt_And_Fittings_R5','MASK');mask.vertex_group=keep.name
original.hide_render=True;original.hide_set(True);bpy.context.view_layer.update()
after=armor.evaluated_get(bpy.context.evaluated_depsgraph_get());after_faces=len(after.data.polygons)
assert before_faces-after_faces==534,(before_faces,after_faces)
assert geometry(original)==original_geometry and geometry(wrap)==wrap_geometry and poses()==old_pose
# New copy has identical shape/UVs; only visibility group data is added.
assert [v.co[:] for v in armor.data.vertices]==original_geometry['co']
assert [list(p.vertices) for p in armor.data.polygons]==original_geometry['faces']
assert {l.name:[x.uv[:] for x in l.data] for l in armor.data.uv_layers}==original_geometry['uvs']
assert list(armor.data.materials)==list(original.data.materials)
(HERE/'_work').mkdir(exist_ok=True);candidate=HERE/'_work/Mameluke_No_Diagonal_Belt_R5.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
candidate_sha=sha(candidate)
armor_name=armor.name;original_name=original.name;wrap_name=wrap.name
# Reopen saved scene to check the actual visible mask and protected sash.
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
armor=bpy.data.objects[armor_name];original=bpy.data.objects[original_name]
assert original.hide_render and not armor.hide_render
assert len(armor.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)==after_faces
assert geometry(bpy.data.objects[wrap_name])==wrap_geometry and poses()==old_pose
manifest={'source':str(source),'source_sha256':source_manifest['candidate_sha256'],
          'candidate':str(candidate),'candidate_sha256':candidate_sha,
          'active_armor':armor.name,'active_wrap':wrap_name,
          'removed_vertices':419,'removed_faces':534,'before_evaluated_faces':before_faces,
          'after_evaluated_faces':after_faces,'original_geometry_uvs_materials_preserved':True,
          'sash_geometry_weights_preserved':True,'rig_pose_preserved':True,
          'scope':'Hide diagonal belt, gold buttons and buckle front/back; no other model, material or pose changes.',
          'coverage':'Saved static equipment visibility and production-light front/rear review; no motion or game checks.',
          'author_review':'pending','installed':False}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved belt removal',json.dumps(manifest),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene
sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_Belt_Removal_Review');receipt=[]
for state in ('before','after'):
    original.hide_render=state!='before';armor.hide_render=state!='after'
    for view,d in [('rear',(0,-1,-.12)),('front',(0,1,-.12))]:
        gk.aim_camera(cam,Vector((0,-.32,1.78)),Vector(d).normalized(),1.1)
        path=HERE/'review'/f'belt_{state}_{view}.png';gk.render_png(cam,path,(650,750))
        receipt.append({'state':state,'view':view,'path':str(path),'sha256':sha(path)})
        print('## rendered',state,view,flush=True)
(HERE/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
