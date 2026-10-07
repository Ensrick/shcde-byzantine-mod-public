"""Private static R18 review helpers; no runtime or installation entry point."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'mounted_posture_r14'))
sys.path.insert(1, str(HERE.parent / 'cosmetics_r12'))
SOURCE_SHA = '15b45ba3b2473ba5770adbc5284788b2625399f2a112e16ce2224ce2b91d8804'
CROSSES = ('hospitaller', 'templar', 'jerusalem')
PATTERNS = ('white_on_team', 'team_on_white', 'quartered')
SHIELDS = ('heater', 'kite', 'cataphract_kite_no_boss')
COATS = ('Bay', 'Black', 'IronGrey', 'Chestnut', 'Palomino', 'White')
FINISHES = ('steel', 'gold')
VIEWS = ('front', 'front_left', 'left', 'back_left', 'back', 'back_right', 'right', 'front_right')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validated(value):
    expected = dict(cross=CROSSES, pattern=PATTERNS, shield=SHIELDS,
                    coat=COATS, finish=FINISHES)
    if set(value) != set(expected) | {'ornaments'}:
        raise ValueError('Selection fields do not match')
    if type(value['ornaments']) is not bool:
        raise ValueError('Round fittings must be a boolean')
    for key, choices in expected.items():
        if value[key] not in choices:
            raise ValueError('Unknown ' + key)
    return dict(value)


DEFAULT = dict(cross='hospitaller', pattern='white_on_team', shield='heater',
               coat='Bay', finish='gold', ornaments=True)


def select(scene, values, black=False):
    import bpy
    import appearance
    values = validated(values)
    appearance.select(scene, values['cross'], values['pattern'], values['shield'],
                      values['finish'], values['ornaments'])
    extra = json.loads(scene['r18_bank'])
    for shape, names in extra['straps'].items():
        for name in names:
            bpy.data.objects[name].hide_render = shape != values['shield']
    for name in extra['checkpoints']:
        bpy.data.objects[name].hide_render = True
    body = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
    body.data.materials[0] = bpy.data.materials[extra['coats'][values['coat']]]
    if black:
        for obj in scene.objects:
            if obj.type != 'MESH' or obj.hide_render:
                continue
            for slot in obj.material_slots:
                if slot.material and slot.material.name in extra['black_materials']:
                    slot.material = bpy.data.materials[extra['black_materials'][slot.material.name]]
    bpy.context.view_layer.update()
