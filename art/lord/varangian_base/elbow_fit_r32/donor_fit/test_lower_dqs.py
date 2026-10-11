"""Narrow R32 test: preserve volume only on the two actual lower donor sleeves."""
import bpy
import hashlib
import json
import sys
from pathlib import Path

REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/waist_connection_r31/fit_v2/Lord_R31_Flexible_Waist.blend')
SOURCE_SHA = '6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
OUT = Path(sys.argv[-1])
OUT.mkdir(parents=True, exist_ok=False)
assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA

sys.path.insert(0, str(REPO / 'art/lord/varangian_base/skirt_restore_r29'))
import model_signature as signatures
names = ['Lord_R30_Scale_lower_l', 'Lord_R30_Scale_lower_r']
def raw_signature(obj):
    mesh = obj.data
    return {'co': signatures.buffer_hash(mesh.vertices, 'co', 'f', len(mesh.vertices) * 3),
            'loops': signatures.buffer_hash(mesh.loops, 'vertex_index', 'i', len(mesh.loops)),
            'weights': signatures.weights_hash(obj),
            'uv': [signatures.buffer_hash(uv.data, 'uv', 'f', len(uv.data) * 2) for uv in mesh.uv_layers]}
before = {name: raw_signature(bpy.data.objects[name]) for name in names}
changes = []
for name in names:
    obj = bpy.data.objects[name]
    mods = [m for m in obj.modifiers if m.type == 'ARMATURE']
    assert len(mods) == 1
    mod = mods[0]
    assert mod.object.name == 'Lord_R26_Original_Quaternius_Arm_Rig'
    assert mod.use_deform_preserve_volume is False
    changes.append({'object': name, 'modifier': mod.name,
                    'field': 'use_deform_preserve_volume', 'before': False, 'after': True})
    mod.use_deform_preserve_volume = True
    assert raw_signature(obj) == before[name], 'Raw sleeve changed outside modifier scope'

candidate = OUT / 'Lord_R32_Lower_Sleeve_DQS_Trial.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), check_existing=False)
receipt = {'status': 'ISOLATED TEST; NOT ACCEPTED OR DEPLOYED',
           'source': str(SOURCE), 'source_sha256': SOURCE_SHA,
           'candidate': str(candidate), 'candidate_sha256': hashlib.sha256(candidate.read_bytes()).hexdigest(),
           'changes': changes, 'raw_sleeves_exact': True,
           'reason': 'Test measured linear mixed-weight elbow contraction without changing garment size, wrists, gloves, original rig or source fists.',
           'review': 'Matched native material views and fresh-file broad preservation audit required.'}
(OUT / 'trial.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA
print('## isolated two-lower-sleeve modifier trial saved', receipt['candidate_sha256'], flush=True)
