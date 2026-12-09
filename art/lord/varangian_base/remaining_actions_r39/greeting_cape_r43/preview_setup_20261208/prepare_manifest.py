"""Bind unchanged R43 inputs to the current CPU-only preview launch envelope.

Reads assets; writes only a small packet in the owning project's private work
directory. It never launches Blender or changes the approved model/animation.
Refresh the full-host census and regenerate this packet after runtime updates.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
PRIVATE = REPO / '.codex-tmp/lord-greeting-preview-20261208'
CASE = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2')
FREEZE_SHA = '355717075d1d51616560f67a4298c6b822838e0e68c052c8dc6fd906cb977372'
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-census', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fixture', action='store_true')
    parser.add_argument('--audit', action='store_true')
    args = parser.parse_args()
    if args.fixture and args.audit:
        raise ValueError('Fixture and saved-audit roles are separate')
    out = args.out.resolve()
    if not out.is_relative_to(PRIVATE.resolve()):
        raise ValueError('Packet must stay in the exact owned private work area')
    census = read(args.host_census)
    count = census['processCount']
    if type(count) is not int or count < 341:
        raise ValueError('Permitted full-host census required; a filtered list is insufficient')
    python_path = str(Path(sys.executable).resolve())
    pwsh_path = str(Path(census['pwsh']).resolve())
    files = {}

    def add(path, expected=None):
        path = Path(path).resolve()
        actual = sha(path)
        if expected is not None and actual != expected:
            raise ValueError('Frozen source changed: ' + str(path))
        files[str(path)] = actual

    for name in ('envelope.py', 'run_host.ps1', 'tiny_fixture.py', 'prepare_manifest.py'):
        add(OWN / name)
    add(python_path)
    add(pwsh_path)
    add(REPO / 'tools/selftest/HiddenDesktopProcess.cs',
        '62bac34b9e02f14ce3c706d88d02698a53b064e7a92898eb3c58ebe6f1e88408')
    add(REPO / 'runtime/cataphract-export-speed-20261029/system_probe.py',
        'e230b8129d2e7c9284bfd61ff98996888238aaa7f6a01cda46f9939b0af97098')
    add(args.host_census)
    packet = dict(schema='lord_r43_tiny_fixture_launch/1' if args.fixture
                  else 'lord_r43_cpu_cloth_9gib_launch/1', input_files=files,
                  python_path=python_path, pwsh_path=pwsh_path,
                  output_root=str(PRIVATE / ('fixture_runs' if args.fixture else 'runs')),
                  scope_process_minimum=max(341, count * 3 // 4),
                  scope_evidence='Permitted full-host CIM census; runtime must independently meet its floor.',
                  review_output='C:/CodexArtReviews/byzantine-lord-greeting-r43-20261208',
                  preserved_appearance='Approved R43 opening-pose shoulder fit; exact R42 body retained.',
                  stage='tiny lifecycle fixture only' if args.fixture else 'CPU cloth solve only',
                  rendering_authorized_by_this_packet=False)
    if not args.fixture:
        freeze_path = CASE / 'FREEZE.json'
        freeze = read(freeze_path)
        if freeze['action']['actor_sha256'] != BODY_SHA:
            raise ValueError('Protected body changed')
        add(freeze_path, FREEZE_SHA)
        for path, digest in freeze['dependencies'].items():
            add(path, digest)
        add(freeze['action']['actor_scene'], BODY_SHA)
        add(freeze['approved_cape'], freeze['approved_cape_sha256'])
        add(freeze['pattern'], freeze['pattern_sha256'])
        prep = CASE / 'prepared'
        prepared = read(prep / 'RESULTS.json')
        add(prep / 'RESULTS.json')
        for name, field in {'input.npz': 'input_sha256', 'ENTRY_GATE.json': 'gate_sha256',
                            'ACTOR_PHASES.json': 'actor_sha256',
                            'STATIC_SIGNATURE.json': 'static_sha256'}.items():
            add(prep / name, prepared[field])
        add(OWN.parent / 'retry_quiet_capacity.py',
            '1798fec6de14c89cdb1057d5c39a45048c97f3c1aac0cbebe7cac8f887c6cd30')
        add(OWN / 'cpu_cloth_dispatch.py')
        preserved = read(CASE.parent / 'resource_failure_exclusive_r2/AFTER_MOVE.json')
        add(CASE.parent / 'resource_failure_exclusive_r2/AFTER_MOVE.json',
            '89aeb0a09fc2d8cb003cbe874154f1e47c207a408d9fd942f478fba2774c860f')
        for row in preserved['mapping']:
            for relative, digest in row['files'].items():
                add(Path(row['archive']) / relative, digest)
        add(preserved['launch_proof']['archive'], preserved['launch_proof']['sha256'])
        add(OWN.parent / 'approved_shoulder_fit/AUTHOR_APPROVAL.json')
        add(OWN.parent / 'approved_shoulder_fit/approved_opening_pose.jpg',
            'adf2f3022ec1732c31ae2c5e5735b33eef7302f57621684bc9e20aa65076d0d7')
        packet.update(freeze_path=str(freeze_path.resolve()), freeze_sha256=FREEZE_SHA)
        if args.audit:
            solve_freeze = CASE / 'dispatch_solve/SOLVE_FREEZE.json'
            completion_path = CASE / 'dispatch_solve/COMPLETED.json'
            completed = read(completion_path)
            if not (completed['status'] == 'COMPLETED'
                    and completed['exit_code'] == completed['caller_exit_code'] == 0
                    and completed['source_hash_unchanged']
                    and completed['freeze_snapshot_unchanged']):
                raise ValueError('Actual unchanged complete solve required before saved audit')
            result_path = Path(freeze['native_out']) / 'RESULTS.json'
            result = read(result_path)
            candidate = Path(result['candidate'])
            add(solve_freeze, completed['freeze_sha256'])
            add(completion_path)
            add(result_path)
            add(candidate, result['candidate_sha256'])
            add(OWN / 'next_stage_20261208/cpu_saved_audit.py')
            add(OWN.parent / 'audit_exclusive.py')
            add(OWN.parent.parent / 'cloth_pipeline/saved_audit_v8/run_saved_audit_v8.py',
                'c24c0b37380eb9330af551f4e922f8668bc3726c57b3b554d575938b3d4ccf74')
            audit_out = CASE / 'saved_audit_20261208_1'
            if audit_out.exists():
                raise ValueError('Preserve existing saved audit; choose a fresh reviewed output')
            packet.update(schema='lord_r43_cpu_saved_audit_9gib_launch/1',
                          stage='CPU saved audit only',
                          output_root=str(PRIVATE / 'audit_runs'),
                          solve_freeze_path=str(solve_freeze.resolve()),
                          solve_freeze_sha256=sha(solve_freeze),
                          candidate_path=str(candidate.resolve()),
                          candidate_sha256=result['candidate_sha256'],
                          audit_out=str(audit_out.resolve()))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(packet, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(packet=str(out), sha256=sha(out), input_files=len(files),
                          fixture=args.fixture, native_launches=0)))


if __name__ == '__main__':
    main()
