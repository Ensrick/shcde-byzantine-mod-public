import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source_idle_r6'))
import source_common as r6
h=r6.h
FIT=json.loads((HERE/'fit.json').read_text())
CANDIDATE=HERE/'Sentinel_Alternate_Back_Shield_R8.blend'
PREPARED=HERE/'_source'/'VikingShield_Source.blend'
PREFIX='Sentinel_Alt_Round_R8_'
MOUNT=PREFIX+'Mount'
def geometry_signature(o):
    return dict(vertices=[list(v.co) for v in o.data.vertices],faces=[list(p.vertices) for p in o.data.polygons],uvs=[list(v.uv) for v in o.data.uv_layers.active.data])
def original_material():
    mat=bpy.data.materials.new('Sentinel_Alt_Round_R8_Source_Material');mat.use_nodes=True
    nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF')
    for kind,socket in [('BaseColor','Base Color'),('Metallic','Metallic'),('Roughness','Roughness'),('NormalOpenGL',None)]:
        path=HERE/'_source'/'2k'/f'Viking_Shield_1_{kind}.png'
        img=bpy.data.images.load(str(path));assert img.size[0]>0
        if kind!='BaseColor':img.colorspace_settings.name='Non-Color'
        img.pack();tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img
        if socket:nt.links.new(tex.outputs['Color'],bs.inputs[socket])
        else:
            normal=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(tex.outputs['Color'],normal.inputs['Color']);nt.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    return mat
def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(HERE/'_source'/'VikingShield.obj'))
    mat=original_material();signature={};names=[]
    for o in list(bpy.data.objects):
        if o.type!='MESH':continue
        original=o.name;o.name=PREFIX+original
        o['source_object']=original;names.append(o.name)
        signature[o.name]=geometry_signature(o)
        o.data.materials.clear();o.data.materials.append(mat)
    (HERE/'source_geometry.json').write_text(json.dumps({n:h.base.digest(v) for n,v in signature.items()},indent=2))
    (HERE/'objects.json').write_text(json.dumps(names,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(PREPARED))
def install():
    names=json.loads((HERE/'objects.json').read_text())
    with bpy.data.libraries.load(str(PREPARED),link=False) as (src,dst):dst.objects=names
    objects=dst.objects
    for o in objects:bpy.context.scene.collection.objects.link(o)
    old=bpy.data.objects['Sentinel_Shield_Back']
    rim=next(o for o in objects if 'RIm' in o.name)
    pts=[rim.matrix_basis@v.co for v in rim.data.vertices]
    scale=FIT['diameter_m']/(max(v.x for v in pts)-min(v.x for v in pts))
    world=Matrix.Translation(Vector(FIT['world_board_centre']))@Matrix.Rotation(math.radians(FIT['tilt_x_deg']),4,'X')@Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(scale,4)@Matrix.Translation(-Vector(FIT['source_board_centre']))
    mount=bpy.data.objects.new(MOUNT,None);bpy.context.scene.collection.objects.link(mount)
    mount.parent=old.parent;mount.parent_type='BONE';mount.parent_bone=old.parent_bone;mount.matrix_world=world
    for o in objects:
        # Library objects have unevaluated world matrices just after append;
        # the stored basis retains OBJ's +Y-to-Blender-+Z axis conversion.
        source_matrix=o.matrix_basis.copy();o.parent=mount;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=source_matrix;o.hide_render=False
    old.hide_render=True;old.hide_viewport=True;bpy.context.view_layer.update()
    return objects
def setup_after():
    if CANDIDATE.exists():
        source=r6.CANDIDATE
        try:r6.CANDIDATE=CANDIDATE;rig,cam=r6.setup_after()
        finally:r6.CANDIDATE=source
        objects=[bpy.data.objects[n] for n in json.loads((HERE/'objects.json').read_text())]
        for o in objects:o.hide_render=False;o.hide_viewport=False
        bpy.data.objects['Sentinel_Shield_Back'].hide_render=True
    else:rig,cam=r6.setup_after();objects=install()
    h.render.HERE=HERE;return rig,cam,objects
