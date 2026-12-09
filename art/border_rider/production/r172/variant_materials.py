"""Reuse the approved R166 recipes on the board in the actual action scene."""
from hashlib import sha256
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE_MATERIALS = HERE.parent/'r166/materials.py'
PREFIXES = ('BR_R89_Display_R133_VikingShieldWood',
            'BR_R89_Display_Sentinel_Alt_Round_R8_VikingShieldWood_Circle')


def shield_board(objects):
    """Require one visible display board carrying the neutral base paint."""
    matches=[]
    for obj in objects:
        if obj.type!='MESH' or obj.hide_render or not obj.name.startswith(PREFIXES):
            continue
        if len(obj.data.vertices)!=211 or len(obj.data.materials)!=3:
            continue
        if sum(p.material_index==2 for p in obj.data.polygons)!=178:
            continue
        material=obj.data.materials[2]
        if material is None or not material.use_nodes or 'SHCDE_Team_Color' not in material.node_tree.nodes:
            continue
        if not material.get('team_mask_output'):
            continue
        matches.append(obj)
    if len(matches)!=1:
        raise ValueError(f'Expected one qualified visible Sentinel board, found {[o.name for o in matches]}')
    return matches[0]


def apply(repo, axis, key):
    import bpy
    text=BASE_MATERIALS.read_text(encoding='utf8')
    needle='board = bpy.data.objects[patterns.DISPLAY_BOARD]'
    if text.count(needle)!=1:
        raise ValueError('Approved R166 material adapter changed')
    text=text.replace(needle,'board = SHIELD_BOARD(bpy.context.scene.objects)')
    values={'__file__':str(BASE_MATERIALS),'SHIELD_BOARD':shield_board}
    exec(compile(text,str(BASE_MATERIALS),'exec'),values)
    result=values['apply'](repo,axis,key)
    result['base_material_recipe_sha256']=sha256(BASE_MATERIALS.read_bytes()).hexdigest()
    result['board_resolver_sha256']=sha256(Path(__file__).read_bytes()).hexdigest()
    return result
