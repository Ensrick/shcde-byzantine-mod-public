"""Read-only saved-native arm/contact capture. No scene save or cloth solve."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

OWN = Path(__file__).resolve().parent
ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
AUTHORITIES = {
    'r37': (Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/Lord_R37_Cloaked_Walk.blend'),
            'cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092'),
    'r34': (Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend'),
            '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'),
}
NAMES = ['Lord_R14_Lamellar_Torso', 'Lord_R14_Belt', 'Lord_R14_Waist_Cushion',
         'Lord_R17_Neck_and_Upper_Chest_Guard', 'Varangian_Armour_Torso',
         'Male_Peasant_Body', 'Lord_R30_Original_Closed_Hands']
for side in ('l', 'r'):
    NAMES += [f'Lord_R30_Scale_{role}_{side}' for role in ('shoulder', 'upper', 'lower')]
    NAMES += [f'Lord_R30_Proximal_Shoulder_Underlay_{side}', f'Lord_R32_Elbow_Underlay_{side}',
              f'Lord_R26_Rigid_Bracer_{side}']

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def capture_mesh(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        co = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3).astype(np.float64)
        matrix = np.array(ev.matrix_world, np.float64)
        world = co @ matrix[:3, :3].T + matrix[:3, 3]
        triangles = np.empty(len(mesh.loop_triangles) * 3, np.int32)
        mesh.loop_triangles.foreach_get('vertices', triangles)
        polys = np.array([t.polygon_index for t in mesh.loop_triangles], np.int32)
        materials = np.array([p.material_index for p in mesh.polygons], np.int32)
        return world, triangles.reshape(-1, 3), polys, materials
    finally:
        ev.to_mesh_clear()

def run():
    key = sys.argv[sys.argv.index('--') + 1]
    path, expected = AUTHORITIES[key]
    assert Path(bpy.data.filepath).resolve() == path.resolve() and sha(path) == expected
    out = ROOT / ('capture_' + key + '_v1')
    out.mkdir(parents=True, exist_ok=False)
    scene = bpy.context.scene
    rows, arrays = {}, {'frames': np.arange(240, 361, dtype=np.int32)}
    for index, name in enumerate(NAMES):
        ob = bpy.data.objects[name]
        assert ob.type == 'MESH' and len(ob.data.vertices) > 0
        rows[name] = {'index': index, 'raw_vertices': len(ob.data.vertices),
                      'hide_render': ob.hide_render, 'hide_viewport': ob.hide_viewport,
                      'modifiers': [{'name': m.name, 'type': m.type,
                          'viewport': m.show_viewport, 'render': m.show_render,
                          'armature': getattr(getattr(m, 'object', None), 'name', None),
                          'preserve_volume': getattr(m, 'use_deform_preserve_volume', None)} for m in ob.modifiers],
                      'materials': [getattr(slot.material, 'name', None) for slot in ob.material_slots],
                      'groups': [g.name for g in ob.vertex_groups],
                      'persistent_attributes': [{'name': a.name, 'domain': a.domain, 'type': a.data_type}
                                                for a in ob.data.attributes]}
    rig_names = ['Shared_Humanoid_CC0_Rig', 'Lord_R26_Original_Quaternius_Arm_Rig']
    bone_rows = []
    for frame in arrays['frames']:
        scene.frame_set(int(frame))
        bpy.context.view_layer.update()
        for name, row in rows.items():
            world, triangles, polygons, materials = capture_mesh(bpy.data.objects[name])
            index = row['index']
            if f'tri_{index}' not in arrays:
                arrays[f'tri_{index}'] = triangles
                arrays[f'polygon_{index}'] = polygons
                arrays[f'material_{index}'] = materials
                arrays[f'world_{index}'] = []
            assert np.array_equal(arrays[f'tri_{index}'], triangles)
            assert np.array_equal(arrays[f'polygon_{index}'], polygons)
            assert np.isfinite(world).all()
            arrays[f'world_{index}'].append(world)
        bone_rows.append({'frame': int(frame), 'rigs': {
            rig_name: {b.name: [list(bpy.data.objects[rig_name].matrix_world @ b.head),
                               list(bpy.data.objects[rig_name].matrix_world @ b.tail)]
                       for b in bpy.data.objects[rig_name].pose.bones
                       if b.name in ('upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r',
                                     'hand_l', 'hand_r', 'spine_01', 'spine_02', 'clavicle_l', 'clavicle_r')}
            for rig_name in rig_names}})
        if int(frame) % 20 == 0:
            print('## R38 actual arm capture', key, int(frame), flush=True)
    for name, value in list(arrays.items()):
        if name.startswith('world_'):
            arrays[name] = np.asarray(value, np.float64)
    np.savez_compressed(out / 'motion.npz', **arrays)
    assert sha(path) == expected
    report = {'source': str(path), 'source_sha256': expected, 'recipe_sha256': sha(__file__),
              'objects': rows, 'phases': {'start': 240, 'end': 360, 'step': 1, 'count': 121},
              'bones': bone_rows, 'motion_sha256': sha(out / 'motion.npz'), 'native_saves': 0,
              'limits': 'Exact evaluated saved-arm geometry/loop triangles, integer walk phases only. Surface contacts, visibility, material/rig preservation and author acceptance are separate. No cloth solve, source save, sprites, runtime, game or desktop.'}
    (out / 'capture.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('## R38 capture completed', key, out, flush=True)

if __name__ == '__main__':
    run()
