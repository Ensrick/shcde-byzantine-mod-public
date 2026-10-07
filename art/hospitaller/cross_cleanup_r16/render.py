"""Fixed production-lighting material comparisons; diagnostic glyph hiding is explicit."""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import selection
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2]);mode=sys.argv[sys.argv.index('--')+3]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_adaptive_sampling=False;scene.cycles.seed=0
scene.render.film_transparent=True;scene.render.dither_intensity=0
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
assert scene.render.engine=='CYCLES' and scene.view_settings.view_transform=='Standard'
assert scene.view_settings.look=='None' and scene.view_settings.exposure==0
bank=json.loads(scene['r12_bank']);base={o.name:o.hide_render for o in scene.objects}
framing={}
body=bank['copies']['Hospitaller R11 | rider body'];mantle=bank['copies']['Hospitaller R11 | shoulder mantle'];cape=bank['copies']['Hospitaller R11 | back cape']
views={
    'body':(.32,(0,-.14,1.77),1.45,10,850,[body,bank['helmet']]),
    'shoulder':(.80,(.04,-.07,1.94),1.3,10,850,[body,mantle,cape,bank['helmet']]),
    'mounted':(.72,(0,-.2,1.4),3.15,18,850,None),
    'front':(0,(0,-.2,1.4),3.15,8,850,None),
    'side':(math.pi/2,(0,-.2,1.4),3.15,8,850,None),
    'back':(math.pi,(0,-.2,1.4),3.15,8,850,None),
    'native':(math.pi/4,(0,-.2,1.7),300/57.37,30,300,None),
}
jobs=[('white_'+n,'templar','team_on_white',n,False) for n in views]
jobs += [('bare_'+n,'templar','team_on_white',n,True) for n in ('body','shoulder')]
if mode=='styles':
    jobs=[(c+'_'+p,c,p,'mounted',False) for c in ('hospitaller','templar','jerusalem') for p in ('white_on_team','team_on_white','quartered')]
elif mode!='proof':
    raise ValueError(mode)


def render(name,stage,view):
    angle,target,scale,elev,size,scope=views[view];target=Vector(target)
    direction=Vector((math.sin(angle),-math.cos(angle),math.tan(math.radians(elev)))).normalized()
    rotation=(-direction).to_track_quat('-Z','Y')
    if scope is None and view!='native':
        bpy.context.view_layer.update();depsgraph=bpy.context.evaluated_depsgraph_get()
        points=[obj.matrix_world@Vector(p) for obj in scene.objects if obj.type=='MESH' and not obj.hide_render
                for p in obj.evaluated_get(depsgraph).bound_box]
        assert points
        right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
        xs=[(p-target).dot(right) for p in points];ys=[(p-target).dot(up) for p in points]
        target+=right*((min(xs)+max(xs))/2)+up*((min(ys)+max(ys))/2)
        scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.08
    scene.camera.location=target+direction*16;scene.camera.rotation_euler=rotation.to_euler()
    scene.camera.data.ortho_scale=scale;scene.render.resolution_x=scene.render.resolution_y=size
    framing[name]=dict(target=list(target),ortho_scale=scale,full_visible_bounds=scope is None and view!='native')
    scene.render.filepath=str(out/f'{stage}_{name}.png');bpy.ops.render.render(write_still=True)


for name,cross,pattern,view,bare in jobs:
    for obj in scene.objects:
        obj.hide_render=base[obj.name]
    selection.select(scene,cross,pattern,'heater','gold',True)
    scope=views[view][-1]
    if scope:
        for obj in scene.objects:
            if obj.type=='MESH':
                obj.hide_render=obj.name not in scope
    diagnostic=[]
    if bare:
        for objname in (body,mantle):
            mat=bpy.data.objects[objname].data.materials[0];nodes,links=mat.node_tree.nodes,mat.node_tree.links
            shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
            mix=shader.inputs['Base Color'].links[0].from_node;assert mix.type=='MIX_RGB'
            old=mix.inputs[0].links[0].from_socket;links.remove(mix.inputs[0].links[0]);mix.inputs[0].default_value=0
            metadata=mat['r11_team_mask_node'];zero=nodes.new('ShaderNodeValue');zero.outputs[0].default_value=0
            mat['r11_team_mask_node']=zero.name;diagnostic.append((mat,mix,old,metadata,zero))
    render(name,'neutral',view)
    saved=[]
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL'),None)
        if not output or not output.inputs['Surface'].is_linked:
            continue
        original=output.inputs['Surface'].links[0].from_socket
        emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=(0,0,0,1)
        if mat.get('r11_team_mask_node'):
            links.new(nodes[mat['r11_team_mask_node']].outputs[0],emission.inputs['Color'])
        links.new(emission.outputs[0],output.inputs['Surface']);saved.append((mat,output,original,emission))
    render(name,'mask',view)
    for mat,output,original,emission in saved:
        mat.node_tree.links.new(original,output.inputs['Surface']);mat.node_tree.nodes.remove(emission)
    for mat,mix,original,metadata,zero in diagnostic:
        mat.node_tree.links.new(original,mix.inputs[0]);mat['r11_team_mask_node']=metadata;mat.node_tree.nodes.remove(zero)
(out/'render_receipt.json').write_text(json.dumps(dict(state='PROPOSED',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    engine='CYCLES',device='CPU',samples=32,adaptive_sampling=False,seed=0,view_transform='Standard',look='None',exposure=0,
    inherited_lighting=True,paired_jobs=len(jobs),jobs=jobs,views=views,framing=framing,diagnostic='bare views hide only the new printed glyph temporarily; not an appearance option'),indent=2))
print(json.dumps(dict(mode=mode,jobs=len(jobs))),flush=True)
