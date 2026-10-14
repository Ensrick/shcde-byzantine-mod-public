"""Freeze only this specific offline comparison; never creates a native output."""
import ast
import hashlib
import json
import os
import sys
from pathlib import Path

OWN = Path(__file__).resolve().parent
ROOT = OWN.parents[1]
REPO = ROOT.parents[3]
BANK = Path('__R39_BIND_WORK_ROOT_FWD__/media/rest_body_v1_source_v1')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    baseline = json.loads((BANK/'FREEZE.json').read_text())
    spec = json.loads((BANK/'SPEC.json').read_text())
    assert sha(BANK/'SPEC.json') == baseline['spec_sha256'] == 'cf81d814be1964437c6ffd151c112b80e84578538247cfbb2d1a0606ec565fd7'
    assert spec['scene']['sha256'] == '73cb57ca39b0d62c82bbba17bb31a60e3fe90a2986e533f97f2bcfad14bfa3f6'
    monitor = ROOT/'cloth_pipeline/dispatch_v7/owned_process.py'
    gate = ROOT/'media/guarded_dispatch_r1/launch_gate_media_v3.py'
    affinity = OWN.parent/'lean_actor/run_authority.py'
    material = ROOT.parent/'skirt_restore_r29/model_signature.py'
    pins = {
        str(monitor): '8ec262d2f5b94e98a6966b57a8ab84dfd634af701ea97bdd4e2b372e83ccc800',
        str(gate): '9f7422060d26bf08704016136da01f5e41bf7308c105c714ad865f574cc5e1db',
        str(affinity): 'b33e8d47c7b144a999358d4eb41c5797224b5c75a701dad507fb7a3e40c4f6c1',
        str(material): '2bc2c1859be57ac2649e277c1a26326b2c787cd1ff3aff19f1fa57d281903e47',
    }
    pins.update(baseline['recipes']); pins.update(baseline['binaries']); pins.update(baseline['input_hashes'])
    for path, digest in pins.items():
        assert sha(path) == digest, ('Original input drift', path)
    for path in [BANK/'SPEC.json', BANK/'FREEZE.json', *OWN.glob('*.py')]:
        if path.suffix == '.py': ast.parse(path.read_text())
        pins[str(path)] = sha(path)
    pins[str(Path(sys.executable))] = sha(sys.executable)
    freeze = dict(schema='lord_r39_rest_four_image_engine_compare/1', repo=str(REPO),
                  source=spec['scene']['path'], source_sha256=spec['scene']['sha256'],
                  original_baseline_sha256='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',
                  blender=str(ROOT/'media/common.py'), media=str(ROOT/'media'),
                  baseline_bank=BANK.name, original_bank_spec_sha256=baseline['spec_sha256'],
                  out='__R39_BIND_WORK_ROOT_FWD__/signature_memory/rest_render_compare_v2',
                  phases=[240, 330], view='front_quarter',
                  engines=[dict(id='cycles_cuda8_optix', engine='CYCLES', samples=8),
                           dict(id='eevee_next32_no_raytracing_review_only', engine='BLENDER_EEVEE_NEXT', samples=32)],
                  owned_process=str(monitor), launch_gate=str(gate), affinity_source=str(affinity),
                  material_guard=str(material), r26_guard=str(ROOT.parent/'arm_reset_r26/guard.py'),
                  r28_guard=str(ROOT.parent/'carry_skirt_r28/clavicle_guard.py'),
                  reset='__R39_BIND_BACKUP_C_FWD__/arm_reset_r26/reset_v5/reset.json',
                  dependencies=pins,
                  limits=[
                      'Four new 480x576 review-only PNGs: source phases240/330 at60Hz; front-quarter only; no complete clip or export.',
                      'Same saved rest actor, original immutable full model/action saved-audit authority, original render_v3 evaluated geometry/rigs/modifier/dependency/framing checks, R26/R28 guards and appearance treatment.',
                      'Original full 188-action source preservation proof remains pinned and unchanged; no streaming digest substitution, lean derivative, scene save, action edit or cloth solve.',
                      'EEVEE has explicitly different lighting fidelity:32samples, raytracing disabled; source material node graphs/links, lights/camera/color/context must remain exactly unchanged during both render paths.',
                      'GPU actual background support/PNG Note stamps untested; unsupported API/device/metadata or any guard mismatch refuses.',
                      'Native timing/four pixels/visual color and gold/shadow/transparency review and any downstream adoption pending. Cape absent; contact classification/author acceptance pending.',
                  ])
    freeze['blender'] = next(path for path in baseline['binaries'] if path.lower().endswith('blender.exe'))
    with (OWN/'FREEZE.json').open('x', encoding='utf-8') as stream:
        json.dump(freeze, stream, indent=2, allow_nan=False); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps(dict(freeze_sha256=sha(OWN/'FREEZE.json'), native_launches=0, output_created=False)))


if __name__ == '__main__':
    main()
