"""Read-only raw/key coordinates from repeated fresh native loads. Never saves a blend."""
import bpy
import hashlib
import json
import sys
import inspect
from array import array
from pathlib import Path
import numpy as np

OUT = Path(sys.argv[sys.argv.index('--') + 1])
OUT.mkdir(parents=True, exist_ok=False)
FILES = {
    'original': Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend'),
    'candidate': Path('C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_donor/arm_v1/Lord_R30_Donor_Arms_Prototype.blend'),
}
NAMES = [
    'Broad shoulder drape and clasp fronts', 'Lord_Full_Cloak',
    'Lord_R10_Native_Free_Cloak', 'Lord_R10_Raw_Cloth_Replay',
    'Lord_R11_Continuous_Cloak', 'Lord_R18_Idle_Native_Cloth_Replay',
    'Lord_R19_Idle_Native_Cloth_Replay', 'Lord_R25_Native_Cape_Replay',
    'R10 active collision Broad shoulder drape and clasp fronts',
    'Varangian back mantle | Corrective bake',
]

def coords(collection):
    buf = array('f', [0]) * (len(collection) * 3)
    collection.foreach_get('co', buf)
    return np.asarray(buf, dtype=np.float32).reshape((-1, 3)).copy()

def sha_array(data):
    return hashlib.sha256(data.tobytes()).hexdigest()

def delta(a, b):
    diff = a - b
    return {'max_abs': float(np.max(np.abs(diff))),
            'changed_float32': int(np.count_nonzero(a.view(np.uint32) != b.view(np.uint32))),
            'numeric_changed': int(np.count_nonzero(a != b))}

def capture(label, all_keys=False):
    rows = {}
    for name in NAMES:
        o = bpy.data.objects.get(name)
        if o is None:
            rows[name] = {'missing': True}
            continue
        mesh = o.data
        raw = coords(mesh.vertices)
        direct = np.asarray([v.co[:] for v in mesh.vertices], dtype=np.float32)
        keys = mesh.shape_keys
        row = {'raw_sha256': sha_array(raw), 'direct_sha256': sha_array(direct),
               'direct_delta': delta(raw, direct), 'vertices': len(raw),
               'mesh_name': mesh.name, 'is_evaluated': mesh.is_evaluated,
               'object_mode': o.mode, 'active_key_index': o.active_shape_key_index,
               'hidden': o.hide_get(), 'hide_viewport': o.hide_viewport,
               'hide_render': o.hide_render, 'shape_keys': None}
        if keys:
            basis = coords(keys.reference_key.data)
            row['shape_keys'] = {'name': keys.name, 'reference_name': keys.reference_key.name,
                'relative': keys.use_relative, 'eval_time': keys.eval_time,
                'basis_sha256': sha_array(basis), 'raw_to_basis': delta(raw, basis),
                'values': [(k.name, k.value, k.mute, k.relative_key.name) for k in keys.key_blocks]}
            if all_keys:
                row['shape_keys']['coordinate_hashes'] = [(k.name, sha_array(coords(k.data))) for k in keys.key_blocks]
                row['shape_keys']['raw_matches_keys'] = [key for key, digest in row['shape_keys']['coordinate_hashes'] if digest == row['raw_sha256']]
        rows[name] = row
    (OUT / (label + '.json')).write_text(json.dumps(rows, indent=2), encoding='utf-8')
    metadata = {
        'filepath': bpy.data.filepath,
        'autoexec_fail': bpy.app.autoexec_fail,
        'autoexec_fail_message': bpy.app.autoexec_fail_message,
        'preferences_use_scripts_auto_execute': bpy.context.preferences.filepaths.use_scripts_auto_execute,
        'texts': [{'name': t.name, 'use_module': t.use_module, 'filepath': t.filepath,
                   'sha256': hashlib.sha256(t.as_string().encode()).hexdigest(),
                   'source': t.as_string()} for t in bpy.data.texts],
        'handlers': {name: [{'name': getattr(f, '__name__', str(f)),
                            'module': getattr(f, '__module__', None),
                            'sourcefile': inspect.getsourcefile(f) if inspect.isfunction(f) else None}
                           for f in getattr(bpy.app.handlers, name)]
                     for name in ['load_pre', 'load_post', 'frame_change_pre', 'frame_change_post',
                                  'depsgraph_update_pre', 'depsgraph_update_post']},
        'driver_namespace_custom_keys': sorted(k for k in bpy.app.driver_namespace if not k.startswith('__')),
        'drivers': [],
    }
    containers = list(bpy.data.objects) + list(bpy.data.meshes) + list(bpy.data.shape_keys) + list(bpy.data.armatures) + list(bpy.data.scenes)
    for data in containers:
        if data.animation_data:
            metadata['drivers'].extend({'id_type': data.bl_rna.identifier, 'id_name': data.name,
                'data_path': f.data_path, 'array_index': f.array_index,
                'type': f.driver.type, 'expression': f.driver.expression,
                'is_valid': f.driver.is_valid, 'use_self': f.driver.use_self}
                for f in data.animation_data.drivers)
    (OUT / (label + '_execution.json')).write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print('## Capture', label, 'raw != basis', [n for n, r in rows.items() if r.get('shape_keys') and r['shape_keys']['raw_to_basis']['changed_float32']], flush=True)
    return rows

states = {}
if bpy.data.filepath:
    states['startup_preframe'] = capture('startup_preframe')
    bpy.context.scene.frame_set(240)
    bpy.context.view_layer.update()
    states['startup_frame240'] = capture('startup_frame240', all_keys=True)
for seq, label in enumerate(['original', 'candidate', 'candidate', 'original']):
    bpy.ops.wm.open_mainfile(filepath=str(FILES[label]))
    prefix = str(seq) + '_' + label
    states[prefix + '_preframe'] = capture(prefix + '_preframe')
    bpy.context.scene.frame_set(240)
    bpy.context.view_layer.update()
    states[prefix + '_frame240'] = capture(prefix + '_frame240', all_keys=seq < 2)

def compare(a, b):
    return {n: {'raw_equal': a[n]['raw_sha256'] == b[n]['raw_sha256'],
                'basis_equal': a[n]['shape_keys']['basis_sha256'] == b[n]['shape_keys']['basis_sha256'],
                'values_equal': a[n]['shape_keys']['values'] == b[n]['shape_keys']['values']}
            for n in NAMES}

report = {'blender_version': bpy.app.version_string,
          'blender_build_hash': bpy.app.build_hash.decode('ascii'),
          'files': {key: {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} for key, path in FILES.items()},
          'paired_frame240': compare(states['0_original_frame240'], states['1_candidate_frame240']),
          'repeat_candidate': compare(states['1_candidate_frame240'], states['2_candidate_frame240']),
          'repeat_original': compare(states['0_original_frame240'], states['3_original_frame240']),
          'preframe_to_frame240': {label: compare(states[label+'_preframe'], states[label+'_frame240']) for label in ['0_original', '1_candidate', '2_candidate', '3_original']},
          'all_key_coordinates_equal': {n: states['0_original_frame240'][n]['shape_keys']['coordinate_hashes'] == states['1_candidate_frame240'][n]['shape_keys']['coordinate_hashes'] for n in NAMES}}
if 'startup_preframe' in states:
    report['startup_vs_fresh_original'] = {label: compare(states['0_original_frame240'], states[label]) for label in ['startup_preframe', 'startup_frame240']}
(OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('## Final', json.dumps(report), flush=True)
