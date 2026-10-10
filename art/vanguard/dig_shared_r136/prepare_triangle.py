"""Independent shape trial: original Cataphract long kite at the approved arm mount."""
import bpy,bmesh,sys,json,hashlib,importlib.util,math
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];O=H/'out'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
source=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-sword-attentive-r121/vanguard_sword_attentive_r121.blend');assert sha(source)=='97dc8e88dfc331579bfc055e2a94ce2164922ad3a3e3a9ac6cdc8cd1b45afc5f'
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1)
paint=mod('_r136_paint',R/'art/vanguard/appearance_r132/pattern_adapter.py');spat=mod('_r136_sword',R/'art/vanguard/spathion_r129/adapter.py');fit=mod('_r136_sheath',R/'art/vanguard/spathion_r131/fit.py');dark=mod('_r136_dark',R/'art/vanguard/team_review_r134/materials.py')
pattern=next(p for p in json.loads(Path('C:/CodexArtWork/vanguard-game-r135/plan.json').read_text())['patterns'] if p['key']=='chevrons_white')
paint.install(pattern);spat.fit();fit.apply();dark.apply();paint.set_team(None)
rig=bpy.data.objects['Vanguard_R73_Original_Motion_Review_Rig'];before={p.name:p.matrix.copy() for p in rig.pose.bones}
old=bpy.data.objects['Vanguard_Kite_Shield'];old_bounds=[(min(v.co[i] for v in old.data.vertices),max(v.co[i] for v in old.data.vertices)) for i in range(3)]
# Preserve the actual approved forearm padding/loops, including original UVs.
straps=old.copy();straps.data=old.data.copy();straps.name='Vanguard_Triangular_Original_Arm_Pad_Straps';straps.animation_data_clear();straps.parent=old;straps.parent_type='OBJECT';straps.parent_bone='';straps.matrix_parent_inverse=Matrix.Identity(4);straps.matrix_basis=Matrix.Identity(4);scene.collection.objects.link(straps)
bm=bmesh.new();bm.from_mesh(straps.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in (4,5)],context='FACES');bm.to_mesh(straps.data);bm.free();assert len(straps.data.polygons)>0
for m in list(straps.modifiers):straps.modifiers.remove(m)
loader=mod('_r136_loader',R/'art/cataphract/shields/load.py');obs=loader.append_variant('long_kite/chevrons_white',old);loader.tint_variant(obs,None)
board=obs['board'];bounds=[(min(v.co[i] for v in board.data.vertices),max(v.co[i] for v in board.data.vertices)) for i in range(3)];scale=(old_bounds[2][1]-old_bounds[2][0])/(bounds[2][1]-bounds[2][0])
center=Vector(((bounds[0][0]+bounds[0][1])/2,0,0));target=Vector((0,old_bounds[1][0]+scale*bounds[1][1],sum(old_bounds[2])/2))
obs['anchor'].matrix_basis=Matrix.Translation(target)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))@Matrix.Translation(-center)
# Apply the same approved .80 brightness gain only to the newly appended team board.
for mat in set(m for ob in (board,obs['paint']) for m in ob.data.materials if m and m.get('team_colour')):
 nt=mat.node_tree;assert dark.NODE not in nt.nodes;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');field=bs.inputs['Base Color'].links[0].from_socket;n=nt.nodes.new('ShaderNodeMixRGB');n.name=dark.NODE;n.blend_type='MULTIPLY';n.inputs[0].default_value=1;n.inputs[2].default_value=(.8,.8,.8,1);nt.links.new(field,n.inputs[1]);nt.links.new(n.outputs[0],bs.inputs['Base Color']);mat['team_mask_strength']=.94
bpy.context.view_layer.update();assert all(max(abs(p.matrix[i][j]-before[p.name][i][j]) for i in range(4) for j in range(4))<1e-7 for p in rig.pose.bones)
scene.frame_start=scene.frame_end=1;scene.frame_set(1);dest=O/'vanguard_triangular_shape_r136_v2.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text());entry=next(e for e in catalog['entries'] if e['key']=='long_kite/chevrons_white')
record={'schema':'vanguard_r136_triangular_shape/1','source_scene':str(source),'source_sha256':sha(source),'donor':entry,'candidate':{'path':dest.relative_to(R).as_posix(),'sha256':sha(dest)},'uniform_scale':scale,'old_local_bounds':old_bounds,'donor_local_bounds':bounds,'carrier_local_matrix':[list(row) for row in obs['anchor'].matrix_basis],'appearance_only':True,'body_pose_unchanged':True,'original_pad_and_straps_uv_preserved':True,'team_gain':.8,'team_mask_strength':.94,'pattern_scope':'White chevrons first shape review; existing nine Vanguard paintings retained. Other paintings require geometry-aware layout review on this shape.','review_scope':'Static frame1 equipped shape proposal; no complete motion collision/attachment certification or native export/variant routing.','author_approved':False,'installed':False}
(O/'triangle_v2.json').write_text(json.dumps(record,indent=2)+'\n');(O/'triangle_cycle.json').write_text(json.dumps({'fps':scene.render.fps/scene.render.fps_base,'duration':0,'phase_times':{'shape_preview':0}})+'\n');print('TRIANGLE_READY',scale,sha(dest),flush=True)
