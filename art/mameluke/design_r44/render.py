"""R44 preview: as R43, but the armour constants use their own weaker, darker tint (team_tint.ARMOR_STRENGTH,
ARMOR_DEPTH); team cloth keeps R43's 0.76. All eight game palettes, upper-body view. Render-time only."""
import bpy, json, sys, hashlib, importlib
sys.dont_write_bytecode = True
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent; R = H.parents[2]
sys.path[:0] = [str(H.parent / 'design_r43'), str(H.parent / 'design_r41'), str(R / 'art/tools'), str(R / 'art/hoplite/sprites'),
                str(R / 'art/shared_gear/recurve_bow')]
import team_tint as tt, gear_kit as gk, render_sprites as rs, recurve_bow as rb

src = json.loads((H.parent / 'design_r42/manifest.json').read_text())
base = next(v for v in src['variants'] if v['trim'] == 'gold')
out = Path('D:/CodexArt/shcde-mameluke-design/design_r44/review'); out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((R / 'art/hoplite/sprites/sprite_config.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(base['candidate']) == base['candidate_sha256']

bpy.ops.wm.open_mainfile(filepath=base['candidate'])
rb = importlib.reload(rb)
rb.MODEL_BLEND = Path(src['native_bow_source']); rb.MODEL_DATA = Path(src['native_bow_data'])
rb.use_model(bpy.data.objects[src['bow_object']], 'bow', 'cavalry')

used = {s.material.name for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE') and not o.hide_render
        for s in o.material_slots if s.material}
R37 = {1: (.0741, .0179, .0109), 2: (.1209, .0312, .0195)}  # R8 palette pair after R37 darkening
armor, cloth = [], []
for m in bpy.data.materials:
    if m.name not in used or not m.use_nodes:
        continue
    for n in m.node_tree.nodes:
        if n.name in ('Original_Plate_Detail_Helmet_Dark_Metal_R8', 'Helmet_Nongold_Palette_R8'):
            idx = (1, 2)
        elif n.name == 'Matching helmet steel R33' or n.name.endswith('deep ruddy red R35'):
            idx = (2,)
        else:
            idx = ()
        for i in idx:
            c = tuple(n.inputs[i].default_value[:3])
            ref = R37[i] if len(idx) == 2 else (.0936, .0234, .0148)
            assert all(abs(a - b) < 6e-4 for a, b in zip(c, ref)), (m.name, n.name, c)
            armor.append((m.name, n.name, i, c))
        if n.type == 'RGB' and n.name in ('SHCDE_Team_Color', 'R6_Team_Tint', 'R10_Team_Tint'):
            cloth.append((m.name, n.name, None, tuple(n.outputs[0].default_value[:3])))
    if m.get('team_colour') and m.name == 'Varangian_Padded_Team':
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        print('## Varangian_Padded_Team base linked=', b.inputs['Base Color'].is_linked if b else None,
              [round(x, 4) for x in b.inputs['Base Color'].default_value[:3]] if b else None, flush=True)
assert len(armor) == 11, len(armor)
print(f'## {len(armor)} armor constants, {len(cloth)} cloth tints', flush=True)


def socket(entry):
    m, n, i, _ = entry
    node = bpy.data.materials[m].node_tree.nodes[n]
    return node.outputs[0] if i is None else node.inputs[i]


ARMOR_KEYS = {(e[0], e[1], e[2]) for e in armor}
strength = {k: tt.ARMOR_STRENGTH if k in ARMOR_KEYS else tt.STRENGTH for k in [(e[0], e[1], e[2]) for e in armor + cloth]}
neutral = {(e[0], e[1], e[2]): tt.neutral_for(e[3], tt.ARMOR_STRENGTH, tt.ARMOR_DEPTH) if e in armor else tt.neutral_for(e[3])
           for e in armor + cloth}
rs.setup_render(cfg, 16); rs.setup_lights(cfg, 'hoplite-b')
sc = bpy.context.scene; sc.render.threads = 2; sc.render.use_border = False; sc.render.use_motion_blur = False
cam = gk.ensure_camera('Mameluke_R44_Team_Review')

pts = []
for name in ('Mameluke_Lower_Helmet_R14', 'Mameluke_Seljuk_Eagle_Shield_R28', 'Mameluke_Fitted_Tapered_Sash_R4'):
    o = bpy.data.objects[name]; pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
lo = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)])
upper_target = (lo + hi) / 2; upper_size = max(hi - lo) * 1.25
views = [('upper', upper_target, (-.6, .8, -.15), upper_size, (600, 600))]

receipt = {'base': base['candidate'], 'base_sha256': base['candidate_sha256'], 'cloth_strength': tt.STRENGTH,
           'armor_strength': tt.ARMOR_STRENGTH, 'armor_depth_vs_darker_ruddy': tt.ARMOR_DEPTH,
           'neutral_srgb': {f'{k[0]}|{k[1]}|{k[2]}': round(v, 5) for k, v in neutral.items()}, 'renders': []}
for idx, (name, rgb) in tt.PALETTES.items():
    for e in armor + cloth:
        k = (e[0], e[1], e[2]); socket(e).default_value = (*tt.apply(neutral[k], idx, strength[k]), 1)
    for view, target, d, size, res in views:
        gk.aim_camera(cam, target, Vector(d).normalized(), size)
        dest = out / f'p{idx}_{name.lower().replace(" ", "_")}_{view}.png'
        gk.render_png(cam, dest, res)
        receipt['renders'].append({'palette': idx, 'name': name, 'view': view, 'path': str(dest), 'sha256': sha(dest)})
        print('## rendered', idx, name, view, flush=True)
assert sha(base['candidate']) == base['candidate_sha256'], 'R42 scene changed'
(H / 'render_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print('## done', out, flush=True)
