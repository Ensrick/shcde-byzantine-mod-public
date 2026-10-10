"""Complete triangular paint shaders from existing art and native geometry.

All modifications are on the 3D gear. Existing flower/crescent symbol images
are sampled at their original physical dimensions. New 10-30mm inset borders
follow actual triangular board geometry; no source image is stretched/edited.
No actor pose, finger, carrier animation or source scene is modified.
"""
import hashlib, json, importlib.util
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

H=Path(__file__).resolve().parent;R=H.parents[2]


def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m


base=module('_r138_triangle_base',H.parent/'game_ready_r137/triangle.py')
boundary=module('_r138_triangle_boundary',H/'boundary.py')
SUPPORTED=base.SUPPORTED+('flower_border','crescent_star')
apply_mask=base.apply_mask


def math_node(nt,operation,a,b=None):
    n=nt.nodes.new('ShaderNodeMath');n.operation=operation
    for i,value in enumerate((a,b)):
        if value is None:continue
        if isinstance(value,(int,float)):n.inputs[i].default_value=value
        else:nt.links.new(value,n.inputs[i])
    return n.outputs[0]


def vector_node(nt,operation,a,b):
    n=nt.nodes.new('ShaderNodeVectorMath');n.operation=operation
    for i,value in enumerate((a,b)):
        if isinstance(value,tuple):n.inputs[i].default_value=value
        else:nt.links.new(value,n.inputs[i])
    return n.outputs['Value'] if operation=='DOT_PRODUCT' else n.outputs['Vector']


def border_shader(nt,uv,outline):
    """Minimum Euclidean distance to each actual outline segment, in metres."""
    distance=None
    for a,b in zip(outline,outline[1:]+outline[:1]):
        p=(a[0],a[1],0);d=(b[0]-a[0],b[1]-a[1],0)
        length=d[0]*d[0]+d[1]*d[1];assert length>1e-12
        delta=vector_node(nt,'SUBTRACT',uv,p)
        t=math_node(nt,'DIVIDE',vector_node(nt,'DOT_PRODUCT',delta,d),length)
        t=math_node(nt,'MINIMUM',math_node(nt,'MAXIMUM',t,0),1)
        scaled=nt.nodes.new('ShaderNodeVectorMath');scaled.operation='SCALE';scaled.inputs[0].default_value=d;nt.links.new(t,scaled.inputs['Scale'])
        closest=vector_node(nt,'ADD',scaled.outputs['Vector'],p)
        diff=vector_node(nt,'SUBTRACT',uv,closest)
        n=nt.nodes.new('ShaderNodeVectorMath');n.operation='LENGTH';nt.links.new(diff,n.inputs[0]);value=n.outputs['Value']
        distance=value if distance is None else math_node(nt,'MINIMUM',distance,value)
    return math_node(nt,'MULTIPLY',math_node(nt,'GREATER_THAN',distance,.010),math_node(nt,'LESS_THAN',distance,.030))


def paint_extra(objects,key):
    assert key in ('flower_border','crescent_star')
    board=objects['board'];source=R/'art/vanguard/appearance_r125/artwork'/(key+'.png')
    rows=json.loads((R/'art/vanguard/appearance_r127/artwork_manifest.json').read_text())
    row=next(x for x in rows if x['key']==key);assert hashlib.sha256(source.read_bytes()).hexdigest()==row['sha256']
    field=R/'art/vanguard/appearance_r132/data'/(key+'_geometry_fields.png')
    receipt=json.loads((R/'art/vanguard/appearance_r132/data_receipt.json').read_text());rec=next(x for x in receipt['patterns'] if x['key']==key)
    assert hashlib.sha256(field.read_bytes()).hexdigest()==rec['data_sha256']
    faces=[list(f.vertices) for f in board.data.polygons if f.material_index==0]
    assert faces and all(f.normal.y<0 for f in board.data.polygons if f.material_index==0)
    outline=boundary.trace([list(v.co) for v in board.data.vertices],faces)
    transform=Matrix(base.approved_fit()['carrier_local_matrix'])
    physical=[transform@Vector((x,0,z)) for x,z in outline['outline']]
    edge=[(v.x,v.z) for v in physical]
    # Copy only the real curved front surface for the painting, including UVs.
    overlay=board.copy();overlay.data=board.data.copy();overlay.name='Vanguard_R138_Triangle_'+key
    overlay.animation_data_clear();bpy.context.scene.collection.objects.link(overlay)
    bm=bmesh.new();bm.from_mesh(overlay.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=0],context='FACES');bm.to_mesh(overlay.data);bm.free()
    for modifier in list(overlay.modifiers):overlay.modifiers.remove(modifier)
    for v in overlay.data.vertices:v.co.y-=.0006
    template=board.data.materials[0];mat=template.copy();mat.name='Vanguard_R138_Physical_'+key
    nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    team=bs.inputs['Base Color'].links[0].from_socket
    neutral=nt.nodes['tint'].inputs[6].links[0].from_socket
    original_render_uv=next((u.name for u in overlay.data.uv_layers if u.active_render),None)
    assert original_render_uv, 'Missing donor texture UV'
    layer=overlay.data.uv_layers.new(name='R138_PhysicalSymbol');border_layer=overlay.data.uv_layers.new(name='R138_PhysicalBorder')
    # Preserve implicit UV selection for original neutral wear/normal textures.
    overlay.data.uv_layers[original_render_uv].active_render=True
    for i,loop in enumerate(overlay.data.loops):
        p=transform@overlay.data.vertices[loop.vertex_index].co
        layer.data[i].uv=((p.x+.260509759)/.521019608,(p.z+.815146685)/1.163746745)
        border_layer.data[i].uv=(p.x,p.z)
    uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=layer.name
    uv_border=nt.nodes.new('ShaderNodeUVMap');uv_border.uv_map=border_layer.name
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(source),check_existing=True);tex.image.pack();tex.extension='CLIP';nt.links.new(uv.outputs['UV'],tex.inputs['Vector'])
    fields=nt.nodes.new('ShaderNodeTexImage');fields.image=bpy.data.images.load(str(field),check_existing=True);fields.image.colorspace_settings.name='Non-Color';fields.image.pack();fields.extension='CLIP';nt.links.new(uv.outputs['UV'],fields.inputs['Vector'])
    split=nt.nodes.new('ShaderNodeSeparateColor');split.mode='RGB';nt.links.new(fields.outputs['Color'],split.inputs[0])
    symbol=math_node(nt,'MULTIPLY',tex.outputs['Alpha'],split.outputs['Red'])
    border=border_shader(nt,uv_border.outputs['UV'],edge)
    alpha=math_node(nt,'MAXIMUM',symbol,border)
    color=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(border,color.inputs[0]);nt.links.new(tex.outputs['Color'],color.inputs[1]);color.inputs[2].default_value=(.84,.833,.715,1) if key=='flower_border' else (.019,.023,.026,1)
    grain=nt.nodes.new('ShaderNodeMixRGB');grain.blend_type='MULTIPLY';grain.inputs[0].default_value=1;nt.links.new(neutral,grain.inputs[1]);nt.links.new(color.outputs[0],grain.inputs[2])
    final=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(alpha,final.inputs[0]);nt.links.new(team,final.inputs[1]);nt.links.new(grain.outputs[0],final.inputs[2]);nt.links.new(final.outputs[0],bs.inputs['Base Color'])
    region=math_node(nt,'SUBTRACT',1,alpha);region.node.name='R138_TeamRegion'
    mat['team_mask_node']=region.node.name;mat['team_mask_strength']=.94;mat['paint_pattern']=key
    overlay.data.materials.clear();overlay.data.materials.append(mat)
    original=objects['paint'];bpy.data.objects.remove(original,do_unlink=True);objects['paint']=overlay
    return {**outline,'physicalArea':outline['nativeArea']*base.approved_fit()['uniform_scale']**2,'sourceSHA256':row['sha256'],'symbolSelectionSHA256':rec['data_sha256'],'borderInsetMetres':[.010,.030],'uniformSymbolMetresPerUV':[.521019608,1.163746745]}


def install(key,carrier):
    assert key in SUPPORTED
    gear=base.install(key if key in base.SUPPORTED else 'cross_bs_gold',carrier)
    if key not in base.SUPPORTED:gear.paint_receipt=paint_extra(gear.objects,key)
    gear.refresh()
    return gear
