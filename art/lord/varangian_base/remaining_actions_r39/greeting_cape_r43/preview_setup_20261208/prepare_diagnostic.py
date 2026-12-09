"""Freeze an explicitly rejected cape for visual diagnosis, never promotion.

The saved numerical audit remains rejected. This packet authorizes only a
bounded read-only CPU preview of the exact measured scene, with WIP labels.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
PRIVATE = REPO / '.codex-tmp/lord-greeting-preview-20261208'
NEXT = OWN / 'next_stage_20261208'
CASE = Path('D:/CodexArtWork/Lord_Greeting_Cape_R43/cloth_tailored_r2')
AUDIT_SHA = 'e7088b198af35579512ca2e07f1fbc29da578e2a7f55efef5aa8ecf2de8ec057'
SCENE_SHA = '8e1960dc2c5a9082f4732444a6d16a108472dc0257c674a85c1a9fedc6381779'
BODY_SHA = '6d442b4e4a01992939c1c065efba8d5774eff2333c9b9bd7c1037b35a2f0b1bf'


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def sha(p):
    with Path(p).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--contract', type=Path, required=True)
    p.add_argument('--worker', type=Path, required=True)
    p.add_argument('--host-census', type=Path, required=True)
    p.add_argument('--revision', type=int, choices=(1, 2), default=1)
    args = p.parse_args()
    contract = read(args.contract)
    # The source-reviewed diagnostic contract supplies the separately named
    # role, not the production PASS render schema or grant.
    fields = contract['role_manifest']
    defaults = contract['private_plan']
    if 'diagnostic' not in fields['schema'] or 'diagnostic' not in defaults['schema']:
        raise ValueError('Separately named diagnostic role required')
    suffix = '' if args.revision == 1 else '_V2'
    plan_path = PRIVATE / ('DIAGNOSTIC_PLAN' + suffix + '.json')
    packet_path = PRIVATE / ('DIAGNOSTIC_LAUNCH' + suffix + '.json')
    receipt = PRIVATE / ('DIAGNOSTIC_RENDER' + suffix + '.json')
    output = Path('C:/CodexArtReviews/lord-greeting-r43-20261208-diagnostic' +
                  ('' if args.revision == 1 else '-v2'))
    if any(x.exists() for x in (plan_path, packet_path, receipt, output)):
        raise ValueError('Fresh owned diagnostic paths required')
    base = read(PRIVATE / 'AUDIT.json')
    census = read(args.host_census)
    if type(census['processCount']) is not int or census['processCount'] < 341:
        raise ValueError('Full permitted host census required')
    files = {}

    def add(path, expected=None):
        path = Path(path).resolve()
        actual = sha(path)
        if expected is not None and actual != expected:
            raise ValueError('Frozen input changed: ' + str(path))
        files[str(path)] = actual

    # Prior audited closure is an inventory, not a new success certificate.
    mutable = {str((OWN / name).resolve()) for name in
               ('envelope.py', 'run_host.ps1', 'prepare_manifest.py')}
    for path, expected in base['input_files'].items():
        add(path, None if path in mutable else expected)
    freeze = read(CASE / 'FREEZE.json')
    build_path = Path(freeze['native_out']) / 'RESULTS.json'
    build = read(build_path)
    audit_path = CASE / 'saved_audit_20261208_1/RESULTS.json'
    audit = read(audit_path)
    add(audit_path, AUDIT_SHA)
    add(build['candidate'], SCENE_SHA)
    if not (build['candidate_sha256'] == audit['candidate_sha256'] == SCENE_SHA
            and build['source_sha256'] == audit['source_sha256'] == BODY_SHA
            and audit['status'] == 'REJECT: actual measured contact(s); no promotion'
            and audit['total_body_crossings'] == 294
            and audit['total_nonadjacent_self_crossings'] == 1229):
        raise ValueError('Exact measured failure required; never synthesize a PASS')
    actor_path = Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v8_verify/ACTOR.json')
    actor = read(actor_path)
    add(actor_path, '83bb445c037376525759b1b7cd9e3f3414f0891147d396500d91bf63ab3b36bc')
    for path, expected in actor['authorities'].items():
        add(path, expected)
    add(actor['hand_profile']['path'], actor['hand_profile']['sha256'])
    r42 = OWN.parent.parent / 'greeting_r42'
    for path in (r42 / 'render.py', r42 / 'prepare_render.py',
                 r42.parent / 'media/pixel_guard.py',
                 r42.parent / 'signature_memory/rest_eevee_motion_v1/render_eevee.py',
                 REPO / 'art/hoplite/sprites/render_sprites.py',
                 REPO / 'art/hoplite/sprites/sprite_config.json',
                 NEXT / 'cpu_render.py', NEXT / 'cpu_render_v2.py',
                 NEXT / 'cpu_render_diagnostic_v1.py',
                 args.worker, args.contract, Path(__file__), args.host_census,
                 Path(sys.executable), Path(census['pwsh']), build_path):
        add(path)
    blender = Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
    add(blender, 'fd21f4b9f9e7ae317d5bb7f27eada83aab3952cb27e245d0e3f8ab810eb277b5')
    plan = dict(schema=defaults['schema'], status=defaults['status'],
                role=defaults['role'], resource_grant=fields['render_grant'],
                max_work_seconds=1200, outer_wall_seconds=1500,
                output_budget_bytes=805306368, scene=build['candidate'],
                scene_sha256=SCENE_SHA, source_body_sha256=BODY_SHA,
                hand_profile=actor['hand_profile']['path'],
                hand_profile_sha256=actor['hand_profile']['sha256'],
                frames=list(range(0, 433, 2)),
                dimensions=defaults['dimensions'],
                progress=str(PRIVATE / ('DIAGNOSTIC_TIMING' + suffix + '.jsonl')),
                views={'front_quarter': [3, -4, .1],
                       'rear_quarter': [-3, 4, .1], 'right_side': [-4, 0, .1]},
                output=str(output), receipt=str(receipt),
                build_receipt=str(build_path.resolve()), audit_receipt=str(audit_path.resolve()),
                audit_receipt_sha256=AUDIT_SHA,
                cape_object='Lord_R39_Native_Cape_greeting_cape_r43_tailored2',
                scope='WIP diagnostic only: saved cape contact audit FAILED (294 body, 1229 self pairs). Exact approved body retained; no approval, sprite export or installation.',
                diagnostic_only=True, author_approved=False, export_allowed=False,
                install_allowed=False, dependencies=dict(files))
    plan_path.write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
    add(plan_path)
    packet = dict(schema=fields['schema'], input_files=files,
                  python_path=str(Path(sys.executable).resolve()), pwsh_path=census['pwsh'],
                  output_root=str(PRIVATE / 'diagnostic_runs'), scope_process_minimum=341,
                  scope_evidence='Permitted host census plus independent fresh runtime visibility.',
                  freeze_path=base['freeze_path'], freeze_sha256=base['freeze_sha256'],
                  blender_path=str(blender), blender_sha256=files[str(blender)],
                  scene_path=build['candidate'], scene_sha256=SCENE_SHA,
                  plan_path=str(plan_path), plan_sha256=sha(plan_path),
                  render_grant=fields['render_grant'], work_seconds=1200,
                  output_budget_bytes=805306368,
                  audit_receipt_path=str(audit_path.resolve()), audit_receipt_sha256=AUDIT_SHA,
                  stage=fields['stage'], rendering_authorized_by_this_packet=True)
    packet_path.write_text(json.dumps(packet, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(manifest=str(packet_path), sha256=sha(packet_path),
                          plan_sha256=sha(plan_path), inputs=len(files), native_launches=0)))


if __name__ == '__main__':
    main()
