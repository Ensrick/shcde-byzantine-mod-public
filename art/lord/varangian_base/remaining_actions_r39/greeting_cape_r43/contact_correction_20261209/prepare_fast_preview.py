"""Pin the closed, observed second cape trial for its comparison preview."""

from pathlib import Path
import sys

import fast_preview
import fast_trial
import trial


def main():
    run = fast_trial.PRIVATE / 'runs/audit'
    end_path = run / 'RESULTS.json'
    guardian_path = run / 'GUARDIAN_RESULT.json'
    end = trial.read(end_path)
    guardian = trial.read(guardian_path)
    audit_path = fast_trial.CASE / 'saved_audit/RESULTS.json'
    report = trial.read(audit_path)
    body = report['total_body_crossings']
    self_pairs = report['total_nonadjacent_self_crossings']
    trial.require(guardian['ps_host_exit_proven'] is True and end['guardian_exit_code'] == 0
                  and end['cleanup_errors'] == [], 'Audit must close before preview')
    passed = report['status'] == fast_preview.PASS and body == self_pairs == 0
    evidence = [audit_path, Path(__file__), end_path, guardian_path]
    if passed:
        pass_path = fast_trial.CASE / 'TRIAL_AUDIT_PASS.json'
        trial.require(end['host_exit_code'] == 0 and pass_path.is_file(),
                      'Passing receipt lacks successful completion')
        evidence.append(pass_path)
    else:
        trial.require(report['status'] == fast_preview.REJECT
                      and body <= 294 and self_pairs <= 1229 and body + self_pairs < 1523,
                      'A diagnostic preview requires improvement over the approved reference')
        trial.require(report['failure'] == "ValueError('Actual measured saved contacts require inspection/correction')",
                      'The measured contact verdict must be the only audit failure')

    plan = dict(stage='render',
                scene_path=str(fast_trial.CANDIDATE.resolve()), scene_sha256=trial.sha(fast_trial.CANDIDATE),
                audit_receipt_path=str(audit_path.resolve()), audit_receipt_sha256=trial.sha(audit_path),
                audit_mode='pass' if passed else 'measured_reject_diagnostic',
                review_output=str(fast_preview.REVIEW), render_receipt=str(fast_trial.PRIVATE / 'RENDER.json'),
                media_receipt=str(fast_trial.PRIVATE / 'MEDIA.json'), package_python=str(Path(sys.executable).resolve()),
                input_files={str(path.resolve()): trial.sha(path) for path in evidence})
    fast_preview.audit_authority(plan)
    output, render_receipt, media_receipt = fast_preview.stage_paths(plan)
    trial.require(not any(path.exists() for path in (output, render_receipt, media_receipt)),
                  'Use fresh stage output and receipts')
    plan_path = fast_trial.PRIVATE / 'plans/render.json'
    trial.write_new(plan_path, plan)
    print(f'Pinned preview of {body} body and {self_pairs} self crossings: {plan_path}')


if __name__ == '__main__':
    main()
