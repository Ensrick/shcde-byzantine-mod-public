"""Record a failed input and bounded replacement, without inventing a cloth pass."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    repo = here.parents[2]
    root = args.root
    old = read(root / 'cloth_j/prepare.json')
    saved = read(root / 'input_scope/verify/receipt.json')
    assert saved['candidate_sha256'] == old['candidate_sha256']
    assert saved['status'].startswith('PASS') and saved['count'] == 1921
    assert all(value == 0 for value in saved['maximum_garment_input_world_error'].values())
    reports = [read(path) for path in (root / 'goal_inputs_j').glob('cloak_0_fixture_*_goals.json')]
    assert len(reports) == 17 and all(row['phases'] == 1921 for row in reports)
    failures = [row for row in reports if row['status'] == 'FAIL']
    assert len(failures) == 1 and failures[0]['conflicting_positive_ids'] == [0, 1]
    assert failures[0]['vertex_deficits'] == failures[0]['edge_shell_deficits'] == 882
    fit_path = root / 'cloth_k/input_pattern_fit.json'
    fit = read(fit_path)
    current = read(root / 'cloth_k/prepare.json')
    assert sha(root / 'cloth_k/inspection_native.blend') == current['candidate_sha256']
    assert fit['source_stage_sha256'] == old['candidate_sha256']
    assert fit['maximum_world_shift'] < fit['unchanged_fit_guard'] == .025
    assert fit['affected_vertices'] == [0, 1, 2, 3, 4]
    assert not fit['actor_changes'] and not fit['pin_weight_changes'] and not fit['physics_changes']
    assert not fit['original_asset_deficits']
    sparse = [read(path) for path in (root / 'goal_diag_k').glob('fixture_*.json')]
    assert len(sparse) == 17 and all(row['status'] == 'PASS' and row['phases'] == 12 for row in sparse)
    layout = read(root / 'body_i_grid_layout_green.json')
    assert layout['status'].startswith('PASS') and layout['view_panels'] == 246
    checkpoint = dict(status='INPUT PATTERN CANDIDATE; full K source/goals/native/render/author gates OPEN',
        body_checkpoint='art/hospitaller/foot_attacks_r27/motion_checkpoint.json',
        failed_j=dict(scene=str(root / 'cloth_j/inspection_native.blend'), sha256=old['candidate_sha256'],
            input_scope_status=saved['status'], input_scope_receipt_sha256=sha(root / 'input_scope/verify/receipt.json'),
            actual_goal_phases=1921, failed_targets=1, source_minimum_gap=failures[0]['minimum_vertex_gap'],
            required_gap=failures[0]['required_vertex_gap'], deficits=1764, native_bake_started=False),
        candidate_k=dict(scene=str(root / 'cloth_k/inspection_native.blend'), sha256=current['candidate_sha256'],
            fit_receipt_sha256=sha(fit_path), fit=fit, sparse_goal_phases=12, sparse_targets=17,
            sparse_status='PASS; not a full-clock gate'),
        full_k_checks='RUNNING; no native cloth output yet', current_review='Codex root self-review, not independent',
        larger_body_preview=dict(path=str(root / 'body_i_grid_v2_proof/overhead_bare.gif'),
            sha256=sha(root / 'body_i_grid_v2_proof/overhead_bare.gif'), panel_gate=layout),
        protected='Original I body/equipment, R16 colour and accepted-for-now R26 run unchanged; no game/runtime/export/install.')
    (here / 'input_checkpoint.json').write_text(json.dumps(checkpoint, indent=2) + '\n', encoding='utf-8')
    board = read(repo / 'PROJECT_WORK_ITEMS.json')
    item = next(item for parent in board['deliverables'] for item in parent['items'] if item['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    extra = (' R27 INPUT FIT CHECKPOINT2026-10-14: I body study unchanged; Jc6fba597 full1921 source/garment clock '
        'readback PASS with0 drift, but actual full positive-goal check FAIL: cloak corner0/edge0-1 lacks Body shell clearance, '
        'min0.0455032 versus0.055;882 vertex/882 edge deficits, no intersections/containment. Native bake never started. '
        'K22d3b0a8 constant input fit moves5 cloak vertices/every raw key by at most0.009869 within unchanged0.025 guard; '
        'no actor/pin/physics/UV/material/topology changes, raw input self/degen0. Twelve-pose/17-target reproduction GREEN, '
        'including full-baseline worst413; full K scope/goals running, no cloth PASS or new ON/OFF yet. '
        'Body-only larger GIF retains all246 native panels and timing; initial label-overlap layout RED retained/corrected. '
        'input_checkpoint.json binds sources/results. Author/full bank/joins/game remain OPEN; no install/runtime changes.')
    assert extra not in item['evidence']
    checklist = repo / 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    oldrow = next(line for line in checklist.read_text(encoding='utf-8').splitlines() if line.startswith('| Descending/overhead cut |'))
    newrow = ('| Descending/overhead cut | R27 BODY-ONLY STUDY I003c5594:161 equipped half poses PASS, exact ready return, '
        'six-view41-frame self-review; motion_checkpoint.json. J full source-clock PASS but pinned cloak Body margin FAIL. '
        'K small constant input-corner fit,12-pose/17-target reproduction GREEN; full K input checks running. '
        'input_checkpoint.json | Native C0/M0/C1, fresh frozen ON/OFF cloth review and author verdict; windup/edge-plane fidelity, joins/game open |')
    note = ('2026-10-14 Sol CHECKPOINT R27 input corner: Jc6fba597 full1921 native input scope PASS/0 drift, '
        'but full41-positive-goal/17-target check FAIL882 vertex+882 edge Body margin deficits at corner0; '
        'no intersections/containment or native bake. K22d3b0a8 static pattern shift max0.009869 across5 cloak vertices/all input keys, '
        'unchanged0.025 guard/body/grips/pins/physics/material/UV/topology; raw source self/degen0. '
        'Same sparse production goal test GREEN12 phases/all17 targets including413 worst baseline; full K scope/goals pending. '
        'I body and R26 run unchanged; body3x2 preview246 exact native panels/timing GREEN after rejected label overlap. '
        'No new baked cloth, approval, export/runtime/install/game. input_checkpoint.json.')
    whole = sorted(path.relative_to(repo).as_posix() for path in here.iterdir() if path.suffix in ('.py', '.md', '.json'))
    spec = dict(whole=whole, rows=[dict(path='PROJECT_WORK_ITEMS.json', text='',
        replace=[[json.dumps(item['evidence'], ensure_ascii=False), json.dumps(item['evidence'] + extra, ensure_ascii=False)]]),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md', text='', replace=[[oldrow, newrow]]),
        dict(path='WORK_LOG.md', text=note)])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    (args.out / 'message.txt').write_text('Checkpoint bounded attack collar input fit and actual source verification\n', encoding='utf-8')


if __name__ == '__main__':
    main()
