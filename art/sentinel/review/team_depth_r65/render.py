"""Deeper source cloth and shield fields, with identical Cycles setup and native masks."""
import hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
UNIT=HERE.parents[1]
OUT=Path('D:/CodexArtReviews/sentinel_team_depth_r65/raw')
OUT.mkdir(parents=True,exist_ok=True)
# Use the frozen R62 setup through its protected-pose capture, without any render loop.
setup=(HERE.parent/'shields_team_r62/render.py').read_text(encoding='utf-8').split("if '--probe' in sys.argv:")[0]
exec(compile(setup,str(__file__),'exec'))
OUT=Path('D:/CodexArtReviews/sentinel_team_depth_r65/raw')
OUT.mkdir(parents=True,exist_ok=True)
items=json.loads((HERE.parent/'team_palette_r64/APPROVED_PATTERNS.json').read_text())['patterns']
import importlib.util
sp=importlib.util.spec_from_file_location('depth_r65',HERE/'materials.py')
depth=importlib.util.module_from_spec(sp);sp.loader.exec_module(depth)
sp=importlib.util.spec_from_file_location('preserve_r65',HERE/'preservation.py')
preserve=importlib.util.module_from_spec(sp);sp.loader.exec_module(preserve)
# Keep imported review-only orphan checkpoints and stored legacy actions in the
# native save as well as the visible assembly; Blender otherwise drops them.
for collection in (bpy.data.objects,bpy.data.actions):
    for block in collection:
        if block.users==0:block.use_fake_user=True
protected=preserve.fingerprint()
print('R65 protected native data captured',flush=True)
cloth_edits=depth.apply([m for m in bpy.data.materials if m.use_nodes and any(n.get('team_preview') for n in m.node_tree.nodes)])
assert cloth_edits
assert protected==preserve.fingerprint()
board=next(o for o in sen.review_shield if 'VikingShieldWood_Circle.000' in o.name)
pose={b.name:tuple(v for row in b.matrix_basis for v in row) for b in sen.rig.pose.bones}
scene=bpy.context.scene
cam=bpy.data.objects['Sentinel_Body_Review_Camera']
scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.samples=32
scene.render.resolution_percentage=100;scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.dither_intensity=0
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.view_settings.exposure=0;scene.view_settings.gamma=1
records=[]
for item in items:
    source=UNIT/item['candidate']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==item['candidate_sha256']
    with bpy.data.libraries.load(str(source),link=False) as (available,loaded):
        loaded.objects=[n for n in available.objects if 'VikingShieldWood_Circle.000' in n]
        assert len(loaded.objects)==1
    board.data=loaded.objects[0].data
    # The appended board's unused donor parent hierarchy has indirect users but
    # no scene ownership. Retain the complete imported hierarchy, not just leaf.
    for block in bpy.data.objects:block.use_fake_user=True
    root.old.show(sen,f)
    # Include legacy non-node materials: the bowstring's light diffuse material
    # must become black in the mask pass instead of supplying a tint signal.
    materials=set(s.material for o in scene.objects if not o.hide_render for s in o.material_slots if s.material)
    for mat in materials:
        if not mat.use_nodes:continue
        for node in mat.node_tree.nodes:
            if node.get('team_preview'):node.inputs[2].default_value=(1,1,1,1)
            if node.name=='SHCDE_Team_Color':node.outputs[0].default_value=(.67,.67,.67,1)
    shield_protected=preserve.fingerprint([board],False)
    shield_edits=depth.apply(board.data.materials)
    assert shield_edits
    assert shield_protected==preserve.fingerprint([board],False)
    if item['number']==1:
        native=OUT.parent/'Sentinel_Team_Depth_R65.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(native),compress=True)
        native_info={'candidate':str(native),'candidate_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),'protected':preserve.fingerprint(),'scope':'Complete current R39/R61 review assembly with deeper cloth and Chi-Rho shield. Export applies the material recipe to each original approved action source.'}
    views=[('rear',135,2.5,(0,-.1,1.05),(400,500)),('close',180,.72,(0,0,1.13),(360,360))]
    if item['number']==1:views.append(('front',45,2.5,(0,-.1,1.05),(400,500)))
    def camera(view):
        label,angle,scale,center,size=view
        sen.tt.rotation_euler.z=math.radians(angle);cam.data.ortho_scale=scale
        cam.location=(0,-8,2.2) if label=='close' else (0,-8,3.9)
        cam.rotation_euler=(Vector(center)-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.resolution_x,scene.render.resolution_y=size
        bpy.context.view_layer.update()
    if '--masks-only' not in sys.argv:
        for view in views:
            camera(view);scene.render.filepath=str(OUT/f'{item["number"]}_{view[0]}_neutral.png')
            bpy.ops.render.render(write_still=True)
    saved=[];signals=[]
    for mat in materials:
        used_nodes=mat.use_nodes
        mat.use_nodes=True
        nt=mat.node_tree
        output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        old=output.inputs['Surface'].links[0].from_socket
        emit=nt.nodes.new('ShaderNodeEmission');emit.inputs['Color'].default_value=(0,0,0,1)
        patterns=[n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_R')]
        garment=any(n.get('team_preview') for n in nt.nodes)
        if patterns:
            assert len(patterns)==1;nt.links.new(patterns[0].outputs[0],emit.inputs['Color'])
            signals.append({'material':mat.name,'mask':patterns[0].name})
        elif garment:
            attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team'
            nt.links.new(attr.outputs['Fac'],emit.inputs['Color']);signals.append({'material':mat.name,'mask':'sprite_team garment faces'})
        if mat.name=='sentinel_b3_string':
            assert not emit.inputs['Color'].is_linked
            assert tuple(emit.inputs['Color'].default_value)==(0,0,0,1)
            signals.append({'material':mat.name,'mask':'fixed prop: black emission, legacy non-node material'})
        nt.links.new(emit.outputs[0],output.inputs['Surface']);saved.append((mat,used_nodes,nt,output,old,emit))
    assert any('sprite_team garment' in s['mask'] for s in signals)
    assert any('Sprite_Team_Mask' in s['mask'] for s in signals)
    scene.view_settings.view_transform='Raw'
    for view in views:
        camera(view);scene.render.filepath=str(OUT/f'{item["number"]}_{view[0]}_mask.png')
        bpy.ops.render.render(write_still=True)
    assert any(s['material']=='sentinel_b3_string' for s in signals)
    for mat,used_nodes,nt,output,old,emit in saved:
        nt.links.new(old,output.inputs['Surface']);nt.nodes.remove(emit);mat.use_nodes=used_nodes
    scene.view_settings.view_transform='Standard'
    assert pose=={b.name:tuple(v for row in b.matrix_basis for v in row) for b in sen.rig.pose.bones}
    records.append({'shield_depth':shield_edits,'number':item['number'],'key':item['key'],'source':item['candidate'],'source_sha256':item['candidate_sha256'],'mask_signals':signals,'pose_exact':True})
    print('PALETTE RAW',item['key'],flush=True)
(HERE/'render_checks.json').write_text(json.dumps({'native':native_info,'cloth_edits':cloth_edits,'patterns':records,'shield_neutral_albedo':depth.CONFIG['shield_linear_albedo'],'cloth_linear_factor':depth.CONFIG['cloth_linear_factor'],'coverage':'Current approved R39 idle + R61 belt axe, 15 matched neutral/mask camera pairs. Material-only source depth preview; original sources unchanged, no sprites/install.'},indent=2)+'\n')
