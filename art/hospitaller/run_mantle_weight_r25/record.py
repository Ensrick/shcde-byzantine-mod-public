"""Record the incomplete investigation and prepare exact owned ledger rows."""
import argparse
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ROOT = Path('D:/SHCDE_Art_Review/hospitaller-run-mantle-weight-r25-20261013')


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    files = ['clean_bake/bake.json', 'clean_bake/inspection_frozen.blend', 'strain.json',
        'static_comparison.json', 'collider_isolation3/diagnostic.json', 'contact_margins.json',
        'contact_shell_stage/contact_shell.json', 'contact_shell_stage/shell_settings.json',
        'contact_shell_stage/moving_probe.json', 'actual_contact_stage/initial_fit.json',
        'actual_contact_stage2/initial_fit.json', 'actual_contact_stage2/fit_progress.npz',
        'reviewer_containment/result_v1.json', 'reviewer_containment/result_actual_board_v2.json',
        'reviewer_containment/result_loadout_v2.json', 'reviewer_containment/result_lower_arm_v1.json',
        'reviewer_containment/lower_arm_reconciliation_v2.json',
        'reviewer_containment/r16_dressed_v1/receipt.json',
        'reviewer_containment/r16_dressed_v1/reference_shape.npz']
    evidence = [dict(path=str(ROOT / name), sha256=sha(ROOT / name)) for name in files]
    checks = ROOT / 'checks_clean'
    evidence += [dict(path=str(path), sha256=sha(path)) for path in checks.glob('*.json')]
    trials = [dict(name='Mass only0.3 to0.6', result='FAILED appearance'),
        dict(name='Mantle wind response0 at original mass', result='FAILED appearance; diagnostic not final no-wind recipe'),
        dict(name='Clean chart/relaxed coupled startup full bake', result='FAILED appearance; no new final video'),
        dict(name='Contact shells0.003, static31 and moving61', result='Reduced extreme strain; FAILED initial proxy containment'),
        dict(name='Actual board/bounded point-and-sample fit', result='FAILED thin-face convergence before simulation'),
        dict(name='Actual board/bounded face fit', result='FAILED unchanged0.20 displacement guard before simulation'),
        dict(name='Shield arm lowered0..40deg only in diagnostic', result='FAILED all sampled initial fits; no saved scene/physics'),
        dict(name='Earlier visible relaxed-idle mantle reference', result='INVALID new starting reference:2self-crossings/199free hardware crossings; not a colour-approval revocation')]
    manifest = dict(date=datetime.date.today().isoformat(), recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        issue='X-ORDERS-03', round='R25', status='INCOMPLETE; appearance not fixed; issue OPEN',
        author_request="The mangle is falling off and bunching up around the helmet. It's turning into a loose scarf. It might need more weight.",
        author_accepted=False, release_allowed=False, new_corrected_preview=None,
        scope='RUN mantle only; alert unchanged/unreviewed. No sprite/runtime/install/game/desktop changes.',
        preserved=dict(rejected_R24H_sha256='45bc8a542cf0bd4342c97637c2a15127f0cc265e0a5dae0beb26e05e4067914c',
            original_R23_body_head_gear_cape_sha256='7838321c98551a4ece7057c37de07abe23226a48cbb1fa9ad73b81df875df5e8',
            R16_colour_source_sha256='7c4efdd2b2a692688710eee020f110122acb878d39ad491fb376191a96bd45d6',
            owned_checkpoints=['184f4615d9', '8347249143']),
        trials=trials, evidence=evidence,
        facts=['Invalid inherited rest:3zero edges/6degenerate triangles/78disjoint self-crossings.',
            'Clean raw chart alone does not fix completed native drape.',
            'Static contact-on first-step maximum edge ratio4.505 versus1.009 with contacts off, fixed body/gear verified.',
            'Inflated convex heater contains14free cloth vertices that are outside the actual concave board.',
            'Actual current supports genuinely intersect starting cloth; not hidden inactive loadout parts.',
            'Real straps and inflated closed copies are simultaneously included; redundancy observed, causal contribution unproven.',
            'Live evaluated solver SUCCESS does not establish valid cloth shape; reopened native cache has no stale initial frames.'],
        remaining=['Valid initial garment fit including thin-face proximity, source-specific readback and hard attachment preservation.',
            'Fresh complete native run and saved raw/frozen fidelity; original body/gear/cape/colour preservation.',
            'Complete native-material multi-angle appearance, garment-identity/actual contact checks, loop/join debt and author verdict.',
            'Selected skin-envelope coverage remains failed; no threshold waiver or release inferred.'],
        numerical_limits=dict(source_world_tolerance=2e-6, initial_fit_world_guard=.20,
            fit_margin_deficit_tolerance=1e-5, selected_skin_coverage_tolerance=.001),
        review=dict(parent='Sol, self-review of geometry/media and producer code',
            independent='/root/run_cloth_review; explicit author authorization; read-only source/recipe/containment/loadout/feasibility reviews',
            original_installed_version_unchanged=True, all_new_variants_uninstalled=True))
    write(HERE / 'manifest.json', manifest)
    write(HERE / 'review_notes.json', dict(status=manifest['status'], author_accepted=False,
        full_action_reviewed=False, corrected_appearance=False,
        opened_evidence=['Mass-only matched121/186/241', 'Wind-off matched186', 'Clean full-bake matched121/186/241',
            'Static restored seed, explicitly not an animation'],
        findings=manifest['facts'], limits=manifest['remaining'],
        no_new_media_promoted=True, independent_review=manifest['review']))
    board = json.loads(subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:PROJECT_WORK_ITEMS.json']))
    item = next(item for parent in board['deliverables'] if parent['id'] == 'X-ORDERS'
        for item in parent['items'] if item['id'] == 'X-ORDERS-03')
    assert item['status'] == 'open'
    old = item['evidence']
    extra = (' R25 INVESTIGATION INCOMPLETE2026-10-13: mass-only/wind-off/clean-start native bake all fail drape. '
        'Live short reproduction isolates immediate extreme strain to object contacts; convex heater falsely contains14free vertices, actual board does not. '
        'Current visible support hardware also intersects cloth. Exact actual-board/bounded initial fits fail before simulation (thin faces, unchanged0.20guard); lowered-arm startup and earlier dressed-reference feasibility fail. '
        'No corrected preview or new installation. Preserve source approvals/old scenes; actual manifest and independent read-only evidence in art/hospitaller/run_mantle_weight_r25. '
        'Proper initial garment/contact fit, complete native motion/appearance/source checks and author verdict remain OPEN; no numeric gate waived.')
    checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    text = subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:' + checklist]).decode()
    old_row = next(row for row in text.splitlines() if row.startswith('| Run/sprint |'))
    new_row = ('| Run/sprint | R25 INCOMPLETE: weight/wind/clean-start trials fail; contact cause and invalid convex-shield proxy reproduced. Actual support fit unresolved; bounded fits/setup references rejected, no new corrected clip. Original R23 motion/head/gear/colour/cape and unreviewed alert preserved; run_mantle_weight_r25/manifest.json | Valid starting fit and complete native motion/contact/appearance/author review; periodic seam, alternate combinations and runtime joins |')
    log = (REPO / 'WORK_LOG.md').read_text(encoding='utf-8')
    head_log = subprocess.check_output(['git', '-C', str(REPO), 'show', 'HEAD:WORK_LOG.md']).decode()
    owned_lines = [line for line in log.splitlines() if line.startswith(('2026-10-13 Sol R25 CONTACT ISOLATION:',
        '2026-10-13 Sol R25 CONTACT CORRECTION:')) and line not in head_log]
    assert len(owned_lines) == 2
    release = ('2026-10-13 Sol R25 INVESTIGATION RESULT / claim released: INCOMPLETE, mantle not fixed. '
        'Mass-only, wind-off and clean-rest full bake fail appearance. Contact-only short reproducer/independent actual geometry audit isolates invalid convex shield volume and overlapping contact shells; current real support intersections remain. '
        'Two bounded initial fits, lowered-arm feasibility and dressed-reference reuse rejected before promotion. All failed sources/logs/metrics and independent reviews preserved in owned R25/D paths. '
        'No new corrected GIF/video, source approval, sprite export, runtime/install/game/desktop action. Original run/head/gear/colour/frozen cape and unreviewed alert retained. '
        'All producers/reviewer jobs finished; proper garment fitting/full native appearance and source/contact/author gates remain OPEN. See R25 manifest/INCIDENT; no installed changes or rollback needed.')
    rows = [dict(path='PROJECT_WORK_ITEMS.json', text='', replace=[[json.dumps(old)[1:-1], json.dumps(old+extra)[1:-1]]]),
        dict(path='ISSUES.md', text='', replace=[[old, old+extra]]),
        dict(path=checklist, text='', replace=[[old_row,new_row]])]
    rows += [dict(path='WORK_LOG.md', text=line) for line in [*owned_lines,release]]
    whole = [path.relative_to(REPO).as_posix() for path in HERE.iterdir() if path.suffix in ('.py','.md','.json')]
    write(args.out / 'spec.json', dict(whole=whole, rows=rows))
    (args.out / 'message.txt').write_text('investigate(hospitaller): isolate mantle contact and dressing failures\n\nPreserve incomplete native trials and independent source evidence.\nNo corrected appearance, release, installation or author acceptance.\n\nAgent: Sol (ChatGPT Codex)\n')
    print('R25 INCOMPLETE RECORD', len(whole), len(rows), flush=True)


if __name__ == '__main__':
    main()
