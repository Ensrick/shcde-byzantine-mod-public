"""Bind the diagnostic to its body source, measured resources and shown GIF."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = REPO / '_work/hospitaller-thrust-cloth-r39'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    bake = read(WORK/'bake_a/bake.json')
    frozen = read(WORK/'bake_a/display_readback.json')
    media = read(WORK/'media.json')
    assert bake['source_pose_max_error'] == 0 and bake['checked_source_phases'] == 145
    assert not frozen['live_physics'] and frozen['frames'] == 145
    assert bake['candidate_sha256'] == media['candidate_sha256'] == frozen['candidate_sha256']
    assert sha(WORK/'bake_a/inspection_frozen.blend') == bake['candidate_sha256']
    assert sha(Path(media['gif'])) == media['gif_sha256']
    for entry in media['sheets'].values():
        assert sha(Path(entry['path'])) == entry['sha256']
    jobs = {name: read(WORK/name/'completed.json') for name in (
        'seed_patterns', 'bake_a_job', 'bake_b_job', 'bake_c_job', 'render_comparison_job')}
    for name in ('seed_patterns', 'bake_a_job', 'render_comparison_job'):
        assert jobs[name]['state'] == 'COMPLETE' and jobs[name]['owned_job_closed']
    report = dict(date='2026-12-09', issue='X-ORDERS-03',
        state='Diagnostic cloak-and-mantle preview, garment fit open',
        source_sha256=bake['source_sha256'], candidate_sha256=bake['candidate_sha256'],
        scene=str(WORK/'bake_a/inspection_frozen.blend'), source_pose_max_error=bake['source_pose_max_error'],
        checked_poses=bake['checked_source_phases'], frozen_samples=frozen['frames'],
        frozen_sample_errors=frozen['maximum_sample_errors'], affected_contact_phases=frozen['affected_phases'],
        exact_native_samples=frozen['exact_native_samples'],
        linear_interpolation_passed=frozen['linear_interpolation_passed'],
        contacts_sha256=sha(WORK/'bake_a/display_readback.json'),
        cloth=[{key: record[key] for key in ('role','seconds','hard_pins','vertices')}
               for record in bake['garments']],
        media=media, preview_texture_limit=1024, live_physics=False,
        jobs={name:{key: job[key] for key in ('state','elapsed_seconds','peak_resident_bytes',
              'peak_commit_bytes','minimum_free_physical_observed','owned_job_closed')}
              for name,job in jobs.items()},
        observed=['Shoulder clipping and a cape catch on the sword side.',
                  'Trial B increased mantle bunching. Trial C failed frozen sample equality.'],
        remaining=['Garment fit', 'Full production views', 'Action joins', 'Native export and in-game review'])
    write(HERE/'review_checkpoint.json', report)
    gib = 2**30
    seconds = sum(g['seconds'] for g in bake['garments'])
    peak = jobs['bake_a_job']['peak_resident_bytes']/gib
    render_peak = jobs['render_comparison_job']['peak_resident_bytes']/gib
    text = (f'R39 diagnostic cloth preview 2026-12-09. Replaced the blanket 18GiB launch threshold with a bounded '
            f'CPU Job and measured reserves. Two native passes {seconds:.1f}s combined, bake peak {peak:.2f}GiB resident; '
            f'paired review render peak {render_peak:.2f}GiB, 1K textures in review process only. '
            'Approved R35 pose and equipment matrices match across 145 half-frame samples. Reopened cloth '
            'integer and interpolated sample errors are reported separately. Shoulder clipping and sword-side cape catch remain. '
            'B worsened mantle self crossings and C failed frozen playback. Two-angle paired GIF for diagnostic review. '
            'Inherited donor-foot precision, fit, joins, full bank and game remain open. '
            'art/hospitaller/thrust_cloth_r39/review_checkpoint.json.')
    board = REPO/'PROJECT_WORK_ITEMS.json'
    item = next(i for parent in read(board)['deliverables'] for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open' and text not in item['evidence']
    old = '          "evidence": ' + json.dumps(item['evidence'],ensure_ascii=False) + ','
    new = '          "evidence": ' + json.dumps(item['evidence']+' '+text,ensure_ascii=False) + ','
    checklist = 'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    pending = 'R39 fresh garments PENDING2026-12-08: memory preflight refused before bake; thrust_cloth_r39/pending_checkpoint.json.'
    preview = ('R39 paired cloth diagnostic 2026-12-09: baked playback, shoulder clipping and cape catch open; '
               'thrust_cloth_r39/review_checkpoint.json.')
    anchor = ' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    whole = [p.relative_to(REPO).as_posix() for p in sorted(HERE.iterdir())
             if p.suffix in ('.md','.py','.json','.ps1') and not p.name.startswith('commit_')]
    rows = [dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[old,new]]),
            dict(path='ISSUES.md',text='',replace=[[anchor,' '+text+anchor]]),
            dict(path=checklist,text='',replace=[[pending,preview]]),
            dict(path='WORK_LOG.md',text='2026-12-09 Sol X-ORDERS-03 '+text)]
    write(HERE/'commit_review_spec.json', dict(whole=whole, rows=rows))
    (HERE/'commit_review_message.txt').write_text('art: render bounded cloak and mantle thrust diagnostic\n',encoding='utf-8')


if __name__ == '__main__':
    main()
