"""Separate native setup: reduce idle settling cost without output fitting."""
from pathlib import Path
import bpy, sys, json
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native import *

mode = 'head_turn'
old = read(W / 'failed_simulation_A/head_turn_setup_receipt.json')
p = R / old['setup']; assert sha(p) == old['setup_sha256']
dest = W / f'{mode}_Native_Setup_B.blend'; assert not dest.exists()
bpy.ops.wm.open_mainfile(filepath=str(p))
s = bpy.context.scene
cape = bpy.data.objects['R109_Current_Idle_Cloth']
cloth = next(m for m in cape.modifiers if m.type == 'CLOTH')
cloth.settings.quality = 8
cloth.settings.air_damping = 5
cloth.collision_settings.collision_quality = 4
# Same original equipped collider surfaces, rigs and keyed input. Unused
# presentation meshes need not evaluate in this isolated simulation scene.
keep = {o.name for o in cloth.collision_settings.collection.objects} | {cape.name}
for ob in s.objects:
    if ob.type == 'MESH' and ob.name not in keep:
        ob.hide_viewport = True
s.frame_set(1); bpy.context.view_layer.update()
retain(); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
rec = dict(old)
rec.update(setup=dest.relative_to(R).as_posix(), setup_sha256=sha(dest),
           cache_version='B', cloth_solver='Blender4.4 native Cloth with same actual collider geometry and keyed input. Air damping5, quality8, collision4; presentation meshes disabled in simulation only. No post-bake fitting.',
           preserved='Mass, tension/shear/bending stiffness, wind/noise, original mesh/UV and pin support unchanged from probe A.')
(H / 'head_turn_setup_receipt_B.json').write_text(json.dumps(rec, indent=2)+'\n', encoding='utf8')
(H / 'head_turn_setup_receipt.json').write_text(json.dumps(rec, indent=2)+'\n', encoding='utf8')
print('## R109 separate native damping/efficiency setup saved', flush=True)
