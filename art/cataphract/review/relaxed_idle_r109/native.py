"""Scoped native helpers; no source writes or import-time Blender operations."""
from pathlib import Path
import bpy,sys,json,hashlib,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(H.parent/'scale_movement_r92')]
import gear_kit as gk,common as c
from native_keys import keys
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def cloth_path(mode):
    version=read(H/f'{mode}_setup_receipt.json').get('cache_version','A')
    return W/f'{mode}_native_cloth_raw_{version}.npz'

def settle_path(mode):
    version=read(H/f'{mode}_setup_receipt.json').get('cache_version','A')
    return H/f'{mode}_cloth_settle{"" if version=="A" else "_"+version}.json'
def raw(ob):
    mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
    for m,_,_ in mods:m.show_viewport=m.show_render=False
    bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
    for m,v,r in mods:m.show_viewport=v;m.show_render=r
    bpy.context.view_layer.update();return q
def graph(m):
    def value(s):
        v=getattr(s,'default_value',None)
        if v is None or isinstance(v,(str,int,float,bool)):return v
        try:return list(v)
        except TypeError:return str(v)
    if m.node_tree is None:
        return c.digest({'diffuse':list(m.diffuse_color),'use_nodes':m.use_nodes,'nodes':[],'links':[]})
    return c.digest({'diffuse':list(m.diffuse_color),'use_nodes':m.use_nodes,'nodes':[{ 'name':n.name,'type':n.bl_idname,
        'inputs':[value(s) for s in n.inputs], 'outputs':[value(s) for s in n.outputs],
        'image_sha':sha_image(n.image) if n.type=='TEX_IMAGE' and n.image else None,
        'ramp':[(e.position,list(e.color)) for e in n.color_ramp.elements] if n.type=='VALTORGB' else None,
        'attributes':{k:getattr(n,k) for k in ['blend_type','data_type','operation','space','uv_map','interpolation','extension','projection','noise_dimensions','normalize'] if hasattr(n,k)}} for n in m.node_tree.nodes],
        'links':sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links)})
def sha_image(im):
    return c.digest({'size':list(im.size),'source':im.source,'colorspace':im.colorspace_settings.name,
                     'packed':hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None})
def action_hash(a):
    return c.digest([{'path':fc.data_path,'index':fc.array_index,'extrapolation':fc.extrapolation,
                     'keys':[(list(k.co),list(k.handle_left),list(k.handle_right),k.handle_left_type,k.handle_right_type,k.interpolation,k.easing) for k in fc.keyframe_points]} for fc in a.fcurves])
def protected():
    return {'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},
        'materials':{m.name:graph(m) for m in bpy.data.materials},
        'images':{im.name:sha_image(im) for im in bpy.data.images},
        'actions':{a.name:action_hash(a) for a in bpy.data.actions},
        'rests':{o.name:c.digest({b.name:c.matrix(b.matrix_local) for b in o.data.bones}) for o in bpy.context.scene.objects if o.type=='ARMATURE'}}
def retain():
    for x in [*bpy.data.materials,*bpy.data.images,*bpy.data.actions]:x.use_fake_user=True
