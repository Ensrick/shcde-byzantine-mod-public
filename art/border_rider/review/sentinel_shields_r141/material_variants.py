"""Bind approved Sentinel paint to an existing posed round board, not new geometry.

No scene load or edits at import. Original surface UV, mount, skinning and mesh
remain untouched; only the copied material and its named pattern UV are added.
"""
import bpy,json,hashlib
from pathlib import Path

REGISTRY='art/sentinel/shield_patterns_r15/APPROVED_PATTERNS.json'
DONOR_BOARD='Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000'
DISPLAY_BOARD='BR_R89_Display_R133_VikingShieldWood'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def topology(mesh):return [list(p.vertices) for p in mesh.polygons]
def uv_values(layer):return [list(v.uv) for v in layer.data]

def apply(repo,board,row,team_rgba):
    source=Path(repo)/'art/sentinel'/row['candidate']
    assert sha(source)==row['candidate_sha256'],source
    original=board.data
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        names=[n for n in src.objects if n==DONOR_BOARD or n.startswith(DONOR_BOARD+'.')]
        assert len(names)==1,(row['key'],names)
        dst.objects=names
    donor=dst.objects[0];mesh=donor.data
    assert len(original.vertices)==len(mesh.vertices)==211
    assert topology(original)==topology(mesh),'Paint topology does not match receiving board'
    assert [p.material_index for p in original.polygons]==[p.material_index for p in mesh.polygons]
    assert sum(p.material_index==2 for p in mesh.polygons)==178
    assert len(original.materials)==len(mesh.materials)==3
    paint=mesh.materials[2]
    assert paint.get('sentinel_pattern')==row['key']
    pattern_uvs=[n.uv_map for n in paint.node_tree.nodes if n.type=='UVMAP']
    assert len(set(pattern_uvs))==1 and pattern_uvs[0].startswith('Sentinel_Round_Pattern_R')
    pattern_uv=pattern_uvs[0]
    # The donor differs only in the pattern projection's explicitly named UV.
    # Original timber/metal/wear textures keep their original render UV layer.
    render_layers=[u for u in original.uv_layers if u.active_render]
    assert len(render_layers)==1,'Expected exactly one original render UV'
    source_uv=render_layers[0]
    assert source_uv and source_uv.name in mesh.uv_layers
    assert uv_values(source_uv)==uv_values(mesh.uv_layers[source_uv.name])
    copied=original.copy();copied.name='R141_'+row['key']+'_posed_board'
    layer=copied.uv_layers.get(pattern_uv) or copied.uv_layers.new(name=pattern_uv)
    for target,value in zip(layer.data,mesh.uv_layers[pattern_uv].data):target.uv=value.uv
    copied.uv_layers.active_index=original.uv_layers.active_index
    for u in copied.uv_layers:u.active_render=u.name==source_uv.name
    mat=paint.copy();mat.name='R141_'+row['key']+'_team_paint'
    mat.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=team_rgba
    copied.materials[2]=mat
    board.data=copied
    assert digest(topology(copied))==digest(topology(original))
    assert uv_values(copied.uv_layers[source_uv.name])==uv_values(source_uv)
    assert tuple(copied.materials[:2])==tuple(original.materials[:2])
    report={'pattern':row['key'],'donor':str(source.relative_to(repo)).replace('\\','/'),
        'donor_sha256':row['candidate_sha256'],'receiving_board':board.name,
        'painted_faces':178,'pattern_uv':pattern_uv,'original_surface_uv':source_uv.name,
        'original_surface_uv_unchanged':True,'topology_and_face_assignments_unchanged':True,
        'original_timber_metal_wear_material_slots_unchanged':True,
        'sprite_team_mask_node':paint.get('team_mask_output'),'team_rgba':list(team_rgba)}
    bpy.data.objects.remove(donor,do_unlink=True)
    return original,copied,mat,report

def restore(board,original,copied,mat):
    board.data=original
    bpy.data.meshes.remove(copied)
    bpy.data.materials.remove(mat)
