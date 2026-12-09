"""Pin an observed cape trial for the next headless preview stage."""
from pathlib import Path
import sys

import preview
import trial


def main():
    run = trial.PRIVATE / 'runs/audit'
    end = trial.read(run / 'RESULTS.json')
    guardian = trial.read(run / 'GUARDIAN_RESULT.json')
    audit_path = trial.CASE / 'saved_audit/RESULTS.json'
    report = trial.read(audit_path)
    counts = report['total_body_crossings'], report['total_nonadjacent_self_crossings']
    audit_passed = report['status'] == preview.PASS and counts == (0, 0)
    trial.require(guardian['ps_host_exit_proven'] is True and end['guardian_exit_code'] == 0
                  and end['cleanup_errors'] == [], 'Audit must close before preview')
    if audit_passed:
        trial.require(end['host_exit_code'] == 0 and (trial.CASE / 'TRIAL_AUDIT_PASS.json').is_file(),
                      'Passing receipt lacks successful completion')
    else:
        trial.require(report['status'] == preview.REJECT and counts[0] <= 294 and counts[1] <= 1229
                      and sum(counts) < 1523, 'Only an improved, fully measured trial merits a diagnostic preview')
        trial.require(report['failure'] == "ValueError('Actual measured saved contacts require inspection/correction')",
                      'The contact verdict must be the only audit failure')
    plan_path = trial.PRIVATE / 'plans/render.json'
    plan = dict(stage='render', scene_path=str(trial.CANDIDATE.resolve()), scene_sha256=trial.sha(trial.CANDIDATE),
                audit_receipt_path=str(audit_path.resolve()), audit_receipt_sha256=trial.sha(audit_path),
                audit_mode='pass' if audit_passed else 'measured_reject_diagnostic',
                review_output=str(preview.REVIEW), render_receipt=str(trial.PRIVATE / 'RENDER.json'),
                media_receipt=str(trial.PRIVATE / 'MEDIA.json'), package_python=str(Path(sys.executable).resolve()),
                input_files={str(p.resolve()): trial.sha(p) for p in (audit_path, Path(__file__), run / 'RESULTS.json',
                                                                      run / 'GUARDIAN_RESULT.json')})
    preview.audit_authority(plan)
    trial.write_new(plan_path, plan)
    print(f'Frozen preview of contact results {counts}: {plan_path}')


if __name__ == '__main__':
    main()
