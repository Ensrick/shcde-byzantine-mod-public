"""Reopen and verify the actual longer physical cloth animation."""
import bpy,json,numpy as np,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[4]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53/secondary')
receipt=json.loads((H/'preview_scene.json').read_text(encoding='utf-8'))
assert hashlib.sha256(Path(receipt['scene']).read_bytes()).hexdigest()==receipt['sha256']
assert hashlib.sha256((W/'cloth_loop.npz').read_bytes()).hexdigest()==receipt['cache_sha256']
bpy.ops.wm.open_mainfile(filepath=receipt['scene'])
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
settings=json.loads((H/'physics_settings.json').read_text(encoding='utf-8'));cache=np.load(W/'cloth_loop.npz')
objects={n:bpy.data.objects[settings['garments'][n]['output_object']] for n in cache.files}
for ob in objects.values():
    for m in ob.modifiers:m.show_viewport=m.show_render=False
checks=[]
for phase in range(129):
    bpy.context.scene.frame_set(phase);bpy.context.view_layer.update()
    guard=safe_pose.require_safe(rig,setup);errors={}
    for name,ob in objects.items():
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
        q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
        error=float(np.abs(q-cache[name][phase]).max());assert error<1e-6;errors[name]=error
    checks.append({'phase':phase,'native_guard':guard,'actual_saved_cloth_coordinate_errors':errors})
def surface_signature(ob):
    uv=np.array([tuple(v.uv) for layer in ob.data.uv_layers for v in layer.data],dtype=np.float32)
    topology=np.array([int(v) for face in ob.data.polygons for v in face.vertices],dtype=np.int32)
    return {'uv_sha256':hashlib.sha256(uv.tobytes()).hexdigest(),
            'topology_sha256':hashlib.sha256(topology.tobytes()).hexdigest(),
            'materials':[slot.material.name if slot.material else None for slot in ob.material_slots]}
preserved={name:surface_signature(ob) for name,ob in objects.items()}
bpy.ops.wm.open_mainfile(filepath=receipt['source']['scene'])
for name in preserved:
    assert surface_signature(bpy.data.objects[settings['garments'][name]['output_object']])==preserved[name],('Saved cloth appearance changed',name)
(H/'reopen_check.json').write_text(json.dumps({'scene_sha256':receipt['sha256'],'checks':checks,'saved_cloth_surface_signatures_unchanged':preserved,
    'scope':'All 129 saved cape/plume samples and original native rider guard. Other equipment and game export remain outside this candidate.'},indent=2),encoding='utf-8')
print('## R53 saved physical loop reopened and verified at 129 samples',flush=True)
