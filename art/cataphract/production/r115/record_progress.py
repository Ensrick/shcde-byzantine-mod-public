"""Commit an actual R115 stage and exact owned work-item evidence, no game claim."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

H = Path(__file__).resolve().parent; R = H.parents[3]
stage = sys.argv[1]; assert stage in ['raw', 'reviewed', 'compatibility', 'source_fit']
W = H / '_work' / ('record_' + stage); W.mkdir(parents=True, exist_ok=True)
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
inputs = read(H / 'inputs.json')
assert sha(R / next(x['scene'] for x in inputs['actions'] if x['action'] == 'rest')) == next(x['sha256'] for x in inputs['actions'] if x['action'] == 'rest')
if stage == 'raw':
    rec = read(H / 'rest_render_receipt.json'); assert rec['sprite_frames'] == 576 and rec['source_original_hand_rigs_actions_unchanged']
    native = read(H / 'rest_geometry.json'); assert max(native['loop_endpoint_error_m'].values()) < 1e-4
    detail = ('R114 approved complete3.6s gentle rest RAW RENDERED:576 native-facing sprites,1152 beauty/mask images,41 original evaluated surfaces including four curve grip/support parts. '
              'Original hand/rig/action/source retained, facing error below1micrometre and exact source endpoint closure. Actual nine installed atlas manifests/pages verified;352MiB per base bank, '
              'eager full-variant products would exceed practical texture memory. Finishing/self-review and full-unit source/variant/owner/timing routing/installation remain pending.')
elif stage == 'reviewed':
    rec = read(H / 'self_review.json'); assert rec['status'] == 'SELF-REVIEWED complete exported rest'
    detail = ('R114 approved rest FINISHED and SELF-REVIEWED at game size:576 poses across all8 facings, source3.6s preserved, nine complete chronological sheets actually opened. '
              'Native3D team mask/transparent art and projected shadow verified; no new pose, hand, geometry, color, outline or sharpening edit. '
              'Private raw/finished backup readback verified. Remaining action/variant/owner-color/long-loop routing, bounded resource implementation, complete package/install and author live acceptance OPEN.')
elif stage == 'compatibility':
    rec = read(H / 'fit_transfer_preflight.json')
    good = [x['action'] for x in rec['actions'] if x['compatible']]
    bad = [x['action'] for x in rec['actions'] if not x['compatible']]
    detail = (f'Read-only native cuff transfer preflight: {len(good)} of14 sources match approved selected actual deform weights/rest bind/topology/UV and original/fitted coordinate states. '
              f'Incompatible actions: {", ".join(bad) if bad else "none"}. Preserve all original hands/actions; no blind transfer or source save. '
              'fit_transfer_preflight.json holds exact per-part differences. Complete fitting/equipped review and remaining actions/variant/runtime/install still OPEN.')
else:
    rec = read(H / 'forward_cuff_D_self_review.json'); backup = read(H / 'forward_cuff_backup.json')
    assert rec['status'].startswith('SELF-REVIEWED') and backup['all_entries_read_back']
    detail = ('Source-specific forward cuff D PROPOSED author review: native1e99f7be, original motion/hand/UV/deform weights/materials/cloth preserved. '
              'Older nine action sources have distinct bindings and measured wrist gaps; raw rest-patch transfer forbidden. A numerical-pass/visual-fail and B/C distance failures retained. '
              'D fits actual source hand cross-section and original cuff geometry:201 half phases left6.03/right7.61mm, actual two-file unchanged UV/topology/weights/whole hand readback. '
              'All153 complete native source-time movie/endpoint panels and matched front/side/quarter views actually inspected; private source/failure/raw backup verified. '
              'Author D verdict and propagation remain pending under art review process; game unchanged. Approved R114 art and completed rest export retained. Full atlases/routing/variants/bounded loading/install/live acceptance OPEN.')
note = ' 2026-10-14 R115 ' + detail + ' art/cataphract/production/r115/README.md; IMPLEMENTATION_NEXT.md and stage receipts.'
data = read(R / 'PROJECT_WORK_ITEMS.json'); parent = next(x for x in data['deliverables'] if x['id'] == 'U-CAT')
versions = [data] + [json.loads(subprocess.check_output(['git', 'show', v + ':PROJECT_WORK_ITEMS.json'], cwd=R).decode('utf8')) for v in ['HEAD', '']]
repl = []
for obj, key in [(parent, 'current_parts')] + [(x, 'evidence') for x in parent['items'] if x['id'] == 'U-CAT-05']:
    old = obj[key]; assert note not in old
    for d in versions:
        p = next(x for x in d['deliverables'] if x['id'] == 'U-CAT'); target = p if obj is parent else next(x for x in p['items'] if x['id'] == obj['id'])
        assert target[key] == old, ('Inspect concurrent owned rows', obj['id'])
    obj[key] = old + note; repl.append([json.dumps(old, ensure_ascii=False), json.dumps(obj[key], ensure_ascii=False)])
snapshot = W / 'board_snapshot'; (snapshot / 'tools').mkdir(parents=True, exist_ok=True)
shutil.copyfile(R / 'tools/project_work_items.py', snapshot / 'tools/project_work_items.py')
(snapshot / 'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8'); shutil.copyfile(R / 'ISSUES.md', snapshot / 'ISSUES.md')
for p in data['deliverables']:
    for ref in p['sources']:
        src, dst = R / ref, snapshot / ref; dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir(): dst.mkdir(parents=True, exist_ok=True)
        else: shutil.copyfile(src, dst)
checks = []
for args in [['--render'], []]:
    p = subprocess.run(['py', '-3', '-X', 'utf8', str(snapshot / 'tools/project_work_items.py'), *args], cwd=R, capture_output=True, text=True, encoding='utf8'); assert p.returncode == 0, p.stdout + p.stderr; checks.append(p.stdout.strip())
old = (R / 'ISSUES.md').read_text(encoding='utf8'); rendered = (snapshot / 'ISSUES.md').read_text(encoding='utf8')
versions = [old] + [subprocess.check_output(['git', 'show', v + ':ISSUES.md'], cwd=R).decode('utf8') for v in ['HEAD', '']]; issues = []
for prefix, index in [('| U-CAT |', 5), ('| U-CAT-05 -', 3)]:
    before = next(x for x in old.splitlines() if x.startswith(prefix)); assert note in next(x for x in rendered.splitlines() if x.startswith(prefix))
    rows = [next(x for x in t.splitlines() if x.startswith(prefix)) for t in versions]
    if len(set(rows)) != 1:
        anchor = os.path.commonprefix(rows).rstrip(); assert len(anchor) > 60 and all(t.count(anchor) == 1 for t in versions); issues.append([anchor, anchor + note + ' '])
    else:
        cells = before.split('|'); cells[index] = cells[index].rstrip() + note + ' '; issues.append([before, '|'.join(cells)])
(H / ('board_' + stage + '.json')).write_text(json.dumps({'official_isolated_render_and_validation': checks, 'foreign_rows_and_statuses_retained': True}, indent=2) + '\n', encoding='utf8')
with (H / 'README.md').open('a', encoding='utf8') as f: f.write('\n2026-10-14 stage **' + stage.upper() + '**: ' + detail + '\n')
spec = {'whole': [p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()],
        'rows': [{'path': 'PROJECT_WORK_ITEMS.json', 'after': None, 'text': '', 'replace': repl},
                 {'path': 'ISSUES.md', 'after': None, 'text': '', 'replace': issues},
                 {'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-14 Codex Cataphract R115 ' + stage.upper() + ':' + note}]}
(W / 'spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
(W / 'message.txt').write_text('art(cataphract): record R115 ' + stage + ' production stage\n\nKeep complete-unit integration and author live acceptance open.\nPreserve original approved inputs and all foreign staged/working rows.\n\nAgent: Codex\n', encoding='utf8')
p = subprocess.run(['py', '-3', '-X', 'utf8', str(R / 'tools/git/rowcommit.py'), str(R), str(W / 'spec.json'), str(W / 'message.txt')], cwd=R, capture_output=True, text=True, encoding='utf8')
(W / 'stdout.txt').write_text(p.stdout, encoding='utf8'); (W / 'stderr.txt').write_text(p.stderr, encoding='utf8')
assert p.returncode == 0, p.stdout + p.stderr
print(p.stdout.strip())
