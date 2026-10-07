"""Actual Cycles close-ups: fixed-world before/after, prints, and isolated arm/board."""
import json
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bmesh
import bpy
from mathutils import Vector
from common import CROSSES, DEFAULT, SHIELDS, select, sha
import fit
import selection

source, candidate, out = map(Path,sys.argv[sys.argv.index('--')+1:][:3])
out.mkdir(parents=True,exist_ok=False)
jobs=[]


def setup(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for obj in bpy.context.scene.objects:
        obj.hide_viewport=False
        obj.hide_set(False)
    scene=bpy.context.scene
    assert scene.render.engine=='CYCLES' and scene.view_settings.view_transform=='Standard'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='CUDA'
    prefs.get_devices()
    for device in prefs.devices:
        device.use=device.type=='CUDA'
    assert any(d.use for d in prefs.devices)
    scene.cycles.device='GPU'
    scene.cycles.samples=32
    scene.cycles.seed=0
    scene.cycles.use_adaptive_sampling=False
    scene.render.film_transparent=True
    scene.render.use_persistent_data=True
    scene.render.dither_intensity=0
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.resolution_x=scene.render.resolution_y=700
    scene.render.resolution_percentage=100
    return scene


def paired(scene,name,target,scale,direction):
    direction=Vector(direction).normalized()
    scene.camera.location=Vector(target)+direction*16
    scene.camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale
    scene.cycles.use_denoising=True
    scene.render.filepath=str(out/f'neutral_{name}.png')
    bpy.ops.render.render(write_still=True)
    saved=[]
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not output or not output.inputs['Surface'].is_linked:
            continue
        old=output.inputs['Surface'].links[0].from_socket
        emission=nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=(0,0,0,1)
        if mat.get('r11_team_mask_node'):
            links.new(nodes[mat['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
        links.new(emission.outputs[0],output.inputs['Surface'])
        saved.append((mat,output,old,emission))
    scene.cycles.use_denoising=False
    scene.render.filepath=str(out/f'mask_{name}.png')
    bpy.ops.render.render(write_still=True)
    for mat,output,old,emission in saved:
        mat.node_tree.links.new(old,output.inputs['Surface'])
        mat.node_tree.nodes.remove(emission)
    jobs.append(dict(name=name,target=list(target),scale=scale,direction=list(direction)))


scene=setup(source)
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
paired(scene,'before',(0,-.22,1.82),4.4,(1,-1,.46))
scene=setup(candidate)
select(scene,DEFAULT)
paired(scene,'after',(0,-.22,1.82),4.4,(1,-1,.46))
bank=json.loads(scene['r12_bank'])
flag=bpy.data.objects[bank['copies']['Mounted lance R11 | swallowtail pennon']]
points,_=fit.evaluated(flag)
target=sum(points,Vector())/len(points)
for cross in CROSSES:
    select(scene,dict(DEFAULT,cross=cross))
    paired(scene,'pennant_'+cross,target,.78,(1,.05,-.22))

# Evaluate the genuine left arm, preserving its UVs/materials; other body regions
# are hidden solely for a diagnostic view of the unchanged palm and remounted straps.
select(scene,DEFAULT)
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
_,_,regions=fit.body_regions(body)
ids=regions['Left_arm']|regions['Left_hand']
assert len(ids)>134
deps=bpy.context.evaluated_depsgraph_get()
mesh=bpy.data.meshes.new_from_object(body.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
arm=bpy.data.objects.new('R18 diagnostic | evaluated actual left arm',mesh)
scene.collection.objects.link(arm)
arm.matrix_world=body.matrix_world.copy()
bm=bmesh.new()
bm.from_mesh(mesh)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in ids],context='VERTS')
bm.to_mesh(mesh)
bm.free()
extra=json.loads(scene['r18_bank'])
for shape in SHIELDS:
    select(scene,dict(DEFAULT,shield=shape))
    keep={arm.name,bank['shields'][shape],*extra['straps'][shape]}
    for obj in scene.objects:
        if obj.type=='MESH':
            obj.hide_render=obj.name not in keep
    paired(scene,'grip_'+shape,(.46,-.38,1.85),1.5,(-1,-.3,.20))
(out/'details_receipt.json').write_text(json.dumps(dict(state='PROPOSED',source_sha256=sha(source),
    candidate_sha256=sha(candidate),engine='CYCLES',inherited_lighting=True,samples=32,device='CUDA',
    jobs=jobs,isolated_arm_vertices=len(arm.data.vertices),no_scene_saved=True),indent=2))
