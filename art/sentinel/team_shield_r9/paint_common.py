import sys,json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'round_shield_r8'))
import shield_common as r8
h=r8.h
CANDIDATE=HERE/'Sentinel_Team_Shield_R9.blend'
WOOD=r8.PREFIX+'VikingShieldWood_Circle.000'
PAINT='Sentinel_Shield_Team_Paint_R9'
RED=(.68,.055,.04);BLUE=(.04,.17,.68)
def selected_faces(o):
    # Imported OBJ retains its raw source coordinates; source +Z is boss-facing.
    faces=[p.index for p in o.data.polygons if p.normal.z>.1]
    assert faces and len(faces)<len(o.data.polygons)
    return faces
def paint():
    o=bpy.data.objects[WOOD];faces=selected_faces(o)
    mat=bpy.data.materials.new(PAINT);mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.72
    team=mat.node_tree.nodes.new('ShaderNodeRGB');team.name='SHCDE_Team_Color';team.label='Team paint color'
    team.outputs[0].default_value=(.67,.67,.67,1)
    mat.node_tree.links.new(team.outputs[0],bs.inputs['Base Color'])
    mat['team_color_region']='shield outward painted board; metallic rim/boss preserved'
    mat.diffuse_color=(.67,.67,.67,1)
    index=len(o.data.materials);o.data.materials.append(mat)
    for i in faces:o.data.polygons[i].material_index=index
    config={'regions':[{'object':WOOD,'material':PAINT,'expected_faces':len(faces)}]}
    h.render.rs.mark_team_region(None,config)
    (HERE/'team_region.json').write_text(json.dumps(config,indent=2))
    return faces
def team(rgb):
    # R6 dressing already supplies garment tint nodes; set their color directly,
    # avoiding a second tint multiply. Team paint is a separate explicit region.
    for mat in bpy.data.materials:
        if not mat.use_nodes:continue
        for node in mat.node_tree.nodes:
            if node.get('team_preview'):node.inputs[2].default_value=(*rgb,1)
    mat=bpy.data.materials[PAINT];color=tuple(.67*v for v in rgb)
    mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(*color,1);mat.diffuse_color=(*color,1)
def setup_after():
    baseline=r8.CANDIDATE
    try:r8.CANDIDATE=CANDIDATE;rig,cam,objects=r8.setup_after()
    finally:r8.CANDIDATE=baseline
    h.render.HERE=HERE;return rig,cam,objects
