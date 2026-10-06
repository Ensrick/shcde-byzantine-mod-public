"""R48 preview: the fanned, individually moving tassel (ornaments48.py) on R47's physics, standing and
riding, each in all eight game palettes (close-up) plus red weapon-side views. Render-time only: no scene saved."""
import bpy, json, sys, hashlib, importlib
sys.dont_write_bytecode = True
from pathlib import Path
from mathutils import Vector

H = Path(__file__).resolve().parent; R = H.parents[2]
sys.path[:0] = [str(H), str(H.parent / 'design_r47'), str(H.parent / 'design_r46'), str(H.parent / 'design_r43'), str(H.parent / 'design_r41'), str(R / 'art/tools'),
                str(R / 'art/hoplite/sprites'), str(R / 'art/shared_gear/recurve_bow')]
import team_tint as tt, pennons as pn, ornaments48 as orn, gear_kit as gk, render_sprites as rs, recurve_bow as rb

src = json.loads((H.parent / 'design_r42/manifest.json').read_text())
base = next(v for v in src['variants'] if v['trim'] == 'gold')
out = Path('D:/CodexArt/shcde-mameluke-design/design_r48/review'); out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((R / 'art/hoplite/sprites/sprite_config.json').read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(base['candidate']) == base['candidate_sha256']

bpy.ops.wm.open_mainfile(filepath=base['candidate'])
rb = importlib.reload(rb)
rb.MODEL_BLEND = Path(src['native_bow_source']); rb.MODEL_DATA = Path(src['native_bow_data'])
rb.use_model(bpy.data.objects[src['bow_object']], 'bow', 'cavalry')
lance = bpy.data.objects[src['lance_object']]
fit = next(s.material for s in lance.material_slots if s.material and 'Lance_Fittings' in s.material.name)
trim_rgb = tuple(fit.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3])

# Costume team cloth, tinted per palette exactly as R43/R45 (armour keeps the R42 darker ruddy).
used = {s.material.name for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE') and not o.hide_render
        for s in o.material_slots if s.material}
cloth = [bpy.data.materials[m].node_tree.nodes[n].outputs[0] for m in used if bpy.data.materials[m].use_nodes
         for n in ('SHCDE_Team_Color', 'R6_Team_Tint', 'R10_Team_Tint') if n in bpy.data.materials[m].node_tree.nodes]
assert len(cloth) == 4, len(cloth)
cloth_neutral = [tt.neutral_for(tuple(s.default_value[:3])) for s in cloth]
pennon_neutral = tt.neutral_for(pn.TEAM_RED)

rs.setup_render(cfg, 16); rs.setup_lights(cfg, 'hoplite-b')
sc = bpy.context.scene; sc.render.threads = 2; sc.render.use_border = False; sc.render.use_motion_blur = False
cam = gk.ensure_camera('Mameluke_R48_Tassel_Review')
col = orn.Lance(lance)
m, axis, trail, normal = pn._frame(lance)
d = normal if normal.x > 0 else -normal                 # camera on the weapon side (-X), facing the cloth
d = (d + Vector((0, 0, -.25))).normalized()

receipt = {'base': base['candidate'], 'base_sha256': base['candidate_sha256'], 'trim_rgb': trim_rgb,
           'team_strength': tt.STRENGTH, 'physics': {}, 'renders': []}
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
ONLY = ARGS.get('only')  # e.g. only=C_tassel re-runs one ornament
for key, build in orn.VARIANTS.items():
  if ONLY and key != ONLY:
    continue
  for state in orn.STATES:
    objs, metrics = build(lance, trim_rgb, state, col)
    receipt['physics'][f'{key}_{state}'] = metrics; print('## physics', key, state, metrics, flush=True)
    bpy.context.view_layer.update()
    team = [n.outputs[0] for o in objs for s in o.material_slots if s.material
            for n in s.material.node_tree.nodes if n.name == pn.PENNON_TEAM]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    pts += [m @ Vector((0, 0, 3.2)), m @ Vector((0, 0, 2.15))]
    lo = Vector([min(p[k] for p in pts) for k in range(3)]); hi = Vector([max(p[k] for p in pts) for k in range(3)])
    target, size = (lo + hi) / 2, max(hi - lo) * 1.08
    for idx, (name, _) in tt.PALETTES.items():
        for s, n in zip(cloth, cloth_neutral): s.default_value = (*tt.apply(n, idx), 1)
        for s in team: s.default_value = (*tt.apply(pennon_neutral, idx), 1)
        gk.aim_camera(cam, target, d, size)
        dest = out / f'{key}_{state}_p{idx}_{name.lower().replace(" ", "_")}.png'; gk.render_png(cam, dest, (420, 420))
        receipt['renders'].append({'variant': key, 'state': state, 'palette': idx, 'name': name, 'view': 'closeup', 'path': str(dest), 'sha256': sha(dest)})
        print('## rendered', key, state, idx, name, flush=True)
        if idx == 1:
            gk.aim_camera(cam, Vector((0, -.55, 1.98)), Vector((1, .20, -.03)).normalized(), 4.65)
            dest = out / f'{key}_{state}_mounted_red.png'; gk.render_png(cam, dest, (510, 600))
            receipt['renders'].append({'variant': key, 'state': state, 'palette': 1, 'name': 'Red', 'view': 'mounted', 'path': str(dest), 'sha256': sha(dest)})
            print('## rendered', key, state, 'mounted', flush=True)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
assert sha(base['candidate']) == base['candidate_sha256'], 'R42 scene changed'
(H / (f'render_receipt_{ONLY}.json' if ONLY else 'render_receipt.json')).write_text(json.dumps(receipt, indent=2) + '\n')
print('## done', out, flush=True)
