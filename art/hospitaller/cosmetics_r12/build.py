"""Build one packed static option bank without editing its protected source."""
import hashlib
import json
import sys
from pathlib import Path
import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import appearance
import gear

source, jerusalem, shield, palette, out = [Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:5]]
neutral = float(sys.argv[sys.argv.index('--')+6])
cfg = json.loads((here / 'catalog.json').read_text())
assert neutral in (.26, .32)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source) == '081462058e34e60d6f1769e8af12fec7430b23873e91e83eaa1474a7a708b8fa'
assert sha(jerusalem) == '4992c2fa41a1420d36f4e23210f2c213bfa4f03694966b9a8e73120441fc2ae1'
assert sha(palette) == 'f25e3821ce5d867f9b103d2a6ca7069ebc021372779a51e88de37a1e42e31ba0'
out.mkdir(parents=True, exist_ok=False)
source_sha = sha(source)
bpy.ops.wm.open_mainfile(filepath=str(source))
for obj in bpy.context.scene.objects:
    if not obj.hide_render:
        obj.hide_viewport = False
        obj.hide_set(False)
bpy.context.view_layer.update()
source_objects = list(bpy.data.objects)
glyphs = {'hospitaller': bpy.data.images['Cross_of_the_Knights_Hospitaller.svg.webp'],
          'templar': next(im for im in bpy.data.images if im.name.startswith('Templar original donor cross | recovered print'))}
with bpy.data.libraries.load(str(jerusalem), link=False) as (available, appended):
    selected = [name for name in available.images if 'jerusalem' in name.lower() and 'emblem' in name.lower()]
    assert len(selected) == 1, selected
    appended.images = selected
glyphs['jerusalem'] = appended.images[0]
copies = {}
for name in ('Hospitaller R11 | rider body', 'Hospitaller R11 | shoulder mantle', 'Hospitaller R11 | back cape',
             'Hospitaller R11 | heater shield', 'Mounted lance R11 | swallowtail pennon',
             'Crusader R11 | plain head cloth', 'Crusader R11 | turned neck seam',
             'Crusader R11 | front dark cloth equal print', 'Crusader R11 | rear dark cloth equal print'):
    copies[name] = gear.copy_object(bpy.data.objects[name], 'R12 | ' + name.split('|')[-1].strip())
bank = {'patterns': {}, 'kit': {}, 'copies': {n: o.name for n, o in copies.items()}}
base_kit = bpy.data.materials['R11 original Hospitaller cross | neutral red barding']
for cross in cfg['crosses']:
    for pattern in cfg['patterns']:
        key = cross + '/' + pattern
        kit = appearance.kit(base_kit, cross, pattern, glyphs[cross], neutral)
        bank['kit'][key] = kit.name
        slots = {}
        for old_name, obj in copies.items():
            original = bpy.data.objects[old_name]
            slot = {}
            for index, material in enumerate(original.data.materials):
                if material == base_kit:
                    slot[str(index)] = kit.name
                elif 'R11 original Hospitaller red |' in material.name:
                    slot[str(index)] = appearance.rider(material, cross, pattern, glyphs[cross], neutral).name
                elif 'R11 plain neutral red |' in material.name:
                    slot[str(index)] = appearance.plain(material, pattern, neutral).name
            assert slot, old_name
            slots[obj.name] = slot
        bank['patterns'][key] = slots

baseline_kit = bpy.data.materials[bank['kit']['hospitaller/white_on_team']]
kite = copies['Hospitaller R11 | heater shield']
heater, heater_receipt = gear.heater(kite, baseline_kit)
cat, cat_receipt = gear.cataphract(kite, shield, baseline_kit)
body = copies['Hospitaller R11 | rider body']
heater_receipt['clearance'] = gear.clear_board(heater, body, native_handle=True)
cat_receipt['clearance'] = gear.clear_board(cat, body)
bank['shields'] = {'kite': kite.name, 'heater': heater.name, 'cataphract_kite_no_boss': cat.name}
bank['shield_paint_slots'] = {'heater': 1, 'cataphract_kite_no_boss': 0}
helmet, helmet_finish, fitting_finish, helmet_receipt = gear.fittings(bpy.data.objects['Helmet'])
bank.update(helmet=helmet.name, helmet_finish=helmet_finish, fitting_finish=fitting_finish, clasps=[], ornaments=[])
for name in ('Crusader R5 | five ventral neck clasps',):
    obj = gear.copy_object(bpy.data.objects[name], 'R12 | neck clasps')
    bank['clasps'].append(obj.name)
ornament, ornament_receipt = gear.ornaments(bpy.data.objects['Crusader R9 | quarter-turned stirrup irons'],
                                           bpy.data.materials[fitting_finish['gold']])
bank['ornaments'].append(ornament.name)
scene = bpy.context.scene
scene['r12_bank'] = json.dumps(bank)
scene['r12_neutral_base_srgb'] = neutral
scene['r12_native_palette'] = json.dumps(json.loads(palette.read_text()))
appearance.select(scene, 'hospitaller', 'white_on_team')
for material in bpy.data.materials:
    if material.name.startswith('R12 '):
        material.use_fake_user = True
external = []
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file:
        path = Path(bpy.path.abspath(im.filepath))
        assert path.is_file(), im.name
        external.append({'name': im.name, 'path': str(path), 'sha256': sha(path)})
bpy.ops.file.pack_all()
assert not any(im.source == 'FILE' and not im.packed_file for im in bpy.data.images)
candidate = out / 'crusader_cosmetics_bank_r12.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
receipt = {'state': 'PROPOSED', 'source_sha256': source_sha, 'candidate_sha256': sha(candidate),
           'jerusalem_sha256': sha(jerusalem), 'shield_sha256': sha(shield), 'palette_sha256': sha(palette),
           'neutral_cloth_srgb': neutral, 'bank': bank, 'glyph_spans': {k: appearance.span(v) for k, v in glyphs.items()},
           'source_objects': [o.name for o in source_objects], 'heater': heater_receipt, 'cataphract': cat_receipt,
           'helmet': helmet_receipt, 'ornaments': ornament_receipt, 'external_images_packed': external,
           'limitations': 'Static option bank only; complete riding fit, anatomy, contacts and motion not certified; no sprites/runtime/install'}
(out / 'build_receipt.json').write_text(json.dumps(receipt, indent=2))
assert sha(source) == source_sha
print(json.dumps({k: receipt[k] for k in ('candidate_sha256', 'neutral_cloth_srgb', 'glyph_spans', 'heater', 'cataphract', 'helmet', 'ornaments')}), flush=True)
