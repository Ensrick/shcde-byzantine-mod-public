"""Ten original palette sets, fixed native cameras/lights, no painted pixels."""
from pathlib import Path
import json, sys, bpy, numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'design_r93'), str(HERE.parent/'design_r89')]
import fit, palettes
source = json.loads((HERE/'scene_receipt.json').read_text())
assert fit.g.sha(source['scene']) == source['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=source['scene'])
scene = bpy.context.scene
scene.frame_set(1)
bpy.context.view_layer.update()

# Keep the previously reviewed detailed private bow in rendered appearances,
# never in a saved/distributable native. Its existing preparation hashes gate it.
sys.path.insert(0, str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
import render_bow_scope
bow_source = json.loads((HERE.parent/'design_r74/saber_render_bow_checks.json').read_text())
assert fit.g.sha(bow.MODEL_BLEND) == bow_source['private_bow_source_sha256']
assert fit.g.sha(bow.MODEL_DATA) == bow_source['private_bow_data_sha256']
bow_object = bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow']
bow_baseline = render_bow_scope.begin(bow_object)
bow.use_model(bow_object, 'bow', 'cavalry')
bpy.context.view_layer.update()
registry = source['registry']
output = Path(source['scene']).parent/'native_palettes'
assert not output.exists()
output.mkdir()
camera = fit.setup_render(16)
all_points = np.array([tuple(p) for obj in scene.objects
                       if obj.type in ['MESH', 'CURVE'] and not obj.hide_render
                       for p in fit.face_points(obj)])
assert len(all_points) > 100000
upper_names = [fit.HEAD, fit.TORSO, fit.HELMET, fit.WRAP, 'CC0_Eyes', 'CC0_Eyebrows',
               'Mameluke_CC0_Black_Beard_R11', 'Mameluke_Seljuk_Eagle_Shield_R28']
upper_points = np.array([tuple(p) for name in upper_names for p in fit.face_points(bpy.data.objects[name])])


def framed(points, direction, padding=.08):
    target = Vector(tuple((points.min(0) + points.max(0)) / 2))
    fit.old.gk.aim_camera(camera, target, direction, 1.)
    bpy.context.view_layer.update()
    inverse = np.array(camera.matrix_world.inverted())
    local = points @ inverse[:3, :3].T + inverse[:3, 3]
    low, high = local[:, :2].min(0), local[:, :2].max(0)
    center = (low + high) / 2
    target += camera.matrix_world.to_3x3().col[0] * float(center[0])
    target += camera.matrix_world.to_3x3().col[1] * float(center[1])
    ortho = float(max(high - low) / (1 - 2*padding))
    fit.old.gk.aim_camera(camera, target, direction, ortho)
    bpy.context.view_layer.update()
    projected = np.array([world_to_camera_view(scene, camera, Vector(tuple(p))) for p in points])
    assert projected[:, :2].min() > padding - 1e-5 and projected[:, :2].max() < 1 - padding + 1e-5
    assert projected[:, 2].min() > 0
    return dict(direction=direction, target=list(target), ortho_m=ortho,
                actual_bounds=[projected[:, :2].min(0).tolist(), projected[:, :2].max(0).tolist()],
                margin_fraction=padding)


quarter = (-.7, 1., -.18)
frames = {'mounted': framed(all_points, quarter), 'upper': framed(upper_points, quarter)}
rows = []


def render(key, name, framing, pixels):
    palettes.apply(registry, key)
    for item in registry[key]['bindings']:
        slot = bpy.data.objects[item['object']].material_slots[item['slot']]
        assert slot.link == 'OBJECT' and slot.material.name == item['material']
    path = output/(key + '_' + name + '.png')
    result = fit.render(camera, path, tuple(framing['direction']), framing['ortho_m'], tuple(framing['target']), pixels)
    rows.append(dict(key=key, view=name, pixels=pixels, framing=framing, **result))
    (HERE/'render_progress.json').write_text(json.dumps(dict(scene_sha256=source['scene_sha256'], images=rows), indent=2))
    print('## R94 native color proof', key, name, flush=True)


for key in registry:
    render(key, 'mounted', frames['mounted'], 900)
    render(key, 'upper', frames['upper'], 800)
# Color readability only, at the established sprite pixel density/elevation.
# No shadow/mask/atlas is generated and these are not installable sprites.
game_direction = (-.7, 1., -float(np.hypot(.7, 1.) * np.tan(np.radians(30.))))
mini_frame = framed(all_points, game_direction)
mini_frame['ortho_m'] = max(mini_frame['ortho_m'], 384/57.37)
mini_frame['pixel_density_px_per_m'] = 384/mini_frame['ortho_m']
mini_frame['elevation_deg'] = 30.
mini_frame['actual_bounds'] = 'Larger fixed pixel-density canvas; full-model fit already checked before expansion.'
for key in registry:
    render(key, 'native_density', mini_frame, 384)
# Opposite views prove hem/boots, saddle underlap and rear coat coverage in both
# trims. They do not stand in for a complete team/loadout/horse-color gallery.
for name, direction in [('front', (0., 1., -.03)), ('side', (1., 0., -.03)), ('back', (0., -1., -.03))]:
    framing = framed(all_points, direction)
    for trim in ['gold', 'silver']:
        render('ruddy_' + trim, name, framing, 900)
palettes.apply(registry, source['default'])
assert render_bow_scope.restore(bow_object, bow_baseline, bow)
assert fit.g.sha(source['scene']) == source['scene_sha256']
assert fit.g.sha(source['source_scene']) == source['source_sha256']
(HERE/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=source['scene_sha256'], images=rows,
    lighting='Production hoplite-b, Cycles CPU16, original Standard color management, one worker.',
    framing='Actual face-bearing evaluated points, fixed cameras across all finish/trim pairs, 8% framing margin.',
    render_only_bow=dict(source_sha256=bow_source['private_bow_source_sha256'], data_sha256=bow_source['private_bow_data_sha256'],
                         policy='Existing detailed private recurve swapped only for render; only imported bow datablocks are removed at completion. Never saved or included in a backup.'),
    scope='Static five finishes x two trims on accepted R93 anatomy; geometry, pose, cloth tint and source worn maps preserved. Other team/horse/loadout/motion/export/game coverage pending.',
    author_review='pending', installed=False), indent=2))
print('## R94 all36 native color proof images complete', flush=True)
