import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'source_idle_r6'))
import source_common as r6
h=r6.h
FIT=json.loads((HERE/'fit.json').read_text())
CANDIDATE=HERE/'Sentinel_Curved_Back_Shield_R7.blend'
NAME='Sentinel_Curved_Shield_Back_R7'
def append_shield():
    with bpy.data.libraries.load(str(HERE/'_source'/'Medieval+shields.blend'),link=False) as (src,dst):dst.objects=[FIT['object']]
    o=dst.objects[0];bpy.context.scene.collection.objects.link(o);o.name=NAME
    for mat in o.data.materials:
        for n in mat.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image:
                path=HERE/'_source'/'textures'/n.image.name
                n.image.filepath=str(path);n.image.reload()
                assert n.image.size[0]>0,str(path)
    return o
def install():
    o=append_shield();old=bpy.data.objects['Sentinel_Shield_Back']
    rig=old.parent
    width=max(v.co.x for v in o.data.vertices)-min(v.co.x for v in o.data.vertices)
    scale=FIT['diameter_m']/width
    world=Matrix.Translation(Vector(FIT['world_board_centre']))@Matrix.Rotation(math.radians(FIT['tilt_x_deg']),4,'X')@Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(scale,4)@Matrix.Translation((0,-FIT['source_board_centre_y'],0))
    o.parent=rig;o.parent_type='BONE';o.parent_bone=old.parent_bone
    o.matrix_world=world
    old.hide_render=True;old.hide_viewport=True;o.hide_render=False;o.hide_viewport=False
    o['source_file']=FIT['source'];o['source_object']=FIT['object'];o['review_scope']='R6 static source stance; shield-only replacement'
    bpy.context.view_layer.update();return o
def setup_after():
    if CANDIDATE.exists():
        source=r6.CANDIDATE
        try:
            r6.CANDIDATE=CANDIDATE;rig,cam=r6.setup_after()
        finally:r6.CANDIDATE=source
        o=bpy.data.objects[NAME];o.hide_render=False;o.hide_viewport=False
        bpy.data.objects['Sentinel_Shield_Back'].hide_render=True
        bpy.data.objects['Sentinel_Shield_Back'].hide_viewport=True
    else:rig,cam=r6.setup_after();o=install()
    h.render.HERE=HERE
    return rig,cam,o
