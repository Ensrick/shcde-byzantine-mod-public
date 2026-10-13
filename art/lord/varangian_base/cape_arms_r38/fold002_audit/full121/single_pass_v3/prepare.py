"""Preserve v2; freeze its binding-reference correction and completed replay proof."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
PREVIOUS = OWN.parent / 'single_pass_v2'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    assert not (OWN / 'FREEZE.json').exists()
    prior = json.loads((PREVIOUS / 'FREEZE.json').read_text())
    for group in ('files_sha256', 'inputs_sha256'):
        assert all(sha(path) == expected for path, expected in prior[group].items())
    assert sha(PREVIOUS / 'audit.py') == '8c1b6aae8a1937b30ca55106c5db0c5505ecfedb0b4a0c31cd382cd4ad8319ec'
    script = (PREVIOUS / 'audit.py').read_text()
    assert script.count("rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']") == 1
    assert script.count("matrix = np.asarray(rig.matrix_world @ rig.pose.bones['spine_03'].matrix)") == 1
    script = script.replace("rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']", "binding_rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']", 1)
    script = script.replace("matrix = np.asarray(rig.matrix_world @ rig.pose.bones['spine_03'].matrix)", "matrix = np.asarray(binding_rig.matrix_world @ binding_rig.pose.bones['spine_03'].matrix)", 1)
    script = script.replace('single_pass_v2/saved_v1', 'single_pass_v3/saved_v1', 1)
    marker = "authority = json.loads((MASS_ROOT / 'source_actor_phases.json').read_text())"
    assert script.count(marker) == 1
    script = script.replace(marker, marker + "\n    retained_actor = json.loads((OWN.parent / 'V1_ACTOR_ACTUAL121.json').read_text())\n    retained_replay = json.loads((OWN.parent / 'V1_REPLAY_ACTUAL241.json').read_text())\n    assert [row['frame'] for row in retained_actor] == list(FRAMES)\n    assert [row['sha256'] for row in retained_actor] == authority['hashes']\n    assert [row['phase'] for row in retained_replay] == [240 + index * .5 for index in range(241)]\n    assert all(row['fixed_tri_sha256'] == tri_digest and row['raw_replay_error_m'] < 1e-6 for row in retained_replay)\n    assert all(row['original_target_error_m'] < 1e-6 and row['native_pin_error_m'] < .0001 for row in retained_replay[::2])", 1)
    marker = "'fixed_native_samples': len(raw), 'raw_integer_replay_phases': 121,"
    assert script.count(marker) == 1
    script = script.replace(marker, marker + "\n              'separate_retained_actor121_receipt_sha256': cap.sha(OWN.parent / 'V1_ACTOR_ACTUAL121.json'),\n              'separate_retained_replay241_receipt_sha256': cap.sha(OWN.parent / 'V1_REPLAY_ACTUAL241.json'),\n              'half_replay_evidence': 'Separate completed241 original observer receipt, bound to same e19 candidate; not repeated here',", 1)
    ast.parse(script)
    # Do not rely on rig iteration ordering for the original-spine target.
    assert not any(isinstance(node, ast.For) and isinstance(node.target, ast.Name) and node.target.id == 'binding_rig' for node in ast.walk(ast.parse(script)))
    with (OWN / 'audit.py').open('x', encoding='utf-8', newline='\n') as output:
        output.write(script)
    files = dict(prior['files_sha256'])
    files[str(PREVIOUS / 'FREEZE.json')] = sha(PREVIOUS / 'FREEZE.json')
    files.update({str(path): sha(path) for path in OWN.glob('*.py')})
    inputs = dict(prior['inputs_sha256'])
    receipts = {OWN.parent / 'V1_ACTOR_ACTUAL121.json': '80398a0cd29186d8d2fa14756bbd554dc3a0bd690197f9a91db0f96b691dbd0d',
                OWN.parent / 'V1_REPLAY_ACTUAL241.json': '408cd9067d496e6905296dd7ef5d5f70eded9d2746cc6068d62cb740409ab30d',
                OWN.parent / 'FREEZE.json': '5ba9d3713208019fc8bfb86a342b71d63c9bd1d33ca7aa2d2417d4d8ea50e39f',
                OWN.parent / 'audit.py': 'd057cd7ad63653cbc704936f1c3de8280e39049df524ad3f28e552cb42038400'}
    for path, expected in receipts.items():
        assert sha(path) == expected
        inputs[str(path)] = expected
    freeze = {**prior, 'status': 'SINGLE-PASS121 V3 FROZEN: BINDING REFERENCE CORRECTED; PRIOR ACTOR/REPLAY PROOFS BOUND',
              'files_sha256': files, 'inputs_sha256': inputs,
              'retained_actor_replay_scope': 'Prior v1 completed sourceActor121 and exact raw/fixed241 replay plus8integer bindings; full contacts were incomplete at27frames. V3 rechecks integer actor/replay/bindings with contacts; no repeated half traversal.'}
    with (OWN / 'FREEZE.json').open('x', encoding='utf-8', newline='\n') as output:
        output.write(json.dumps(freeze, indent=2) + '\n')
    print(json.dumps({'status': freeze['status'], 'audit_sha256': sha(OWN / 'audit.py'), 'freeze_sha256': sha(OWN / 'FREEZE.json')}, indent=2))


if __name__ == '__main__':
    main()
