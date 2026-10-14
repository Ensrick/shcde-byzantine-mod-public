"""Private-index source/export checkpoint, preserving all foreign tracker rows."""
from pathlib import Path
import json, os, shutil, subprocess

H = Path(__file__).resolve().parent; R = H.parents[3]
W = H / '_work/checkpoint'; W.mkdir(parents=True, exist_ok=True)
read = lambda p: json.loads(p.read_text(encoding='utf8'))
note = (' 2026-10-14 R115 approved-source production started: art/cataphract/production/r115/README.md, inputs.json and native_source_audit.json. '
        'Fourteen actual native action files verified unchanged; all original hand coordinate hashes agree. Frozen R114 rest export recipe preserves all four actual CURVE forearm supports, native evaluated facing snapshots, full3.6s source, 3D masks and projected shadows. '
        'Official read-only SE currency check CURRENT2.14.1. Full-source action propagation, full variant/owner-color/long-loop routing, complete atlases and committed game install pending. No incomplete walk pilot or game write.')
data = read(R / 'PROJECT_WORK_ITEMS.json'); parent = next(x for x in data['deliverables'] if x['id'] == 'U-CAT')
repl = []
versions = [data] + [json.loads(subprocess.check_output(['git', 'show', v + ':PROJECT_WORK_ITEMS.json'], cwd=R).decode('utf8')) for v in ['HEAD', '']]
for obj, key in [(parent, 'current_parts')] + [(x, 'evidence') for x in parent['items'] if x['id'] == 'U-CAT-05']:
    old = obj[key]
    for d in versions:
        p = next(x for x in d['deliverables'] if x['id'] == 'U-CAT'); target = p if obj is parent else next(x for x in p['items'] if x['id'] == obj['id'])
        assert target[key] == old, ('Inspect concurrent owned rows', obj['id'])
    obj[key] = old + note; repl.append([json.dumps(old, ensure_ascii=False), json.dumps(obj[key], ensure_ascii=False)])
snapshot = W / 'board_snapshot'; (snapshot / 'tools').mkdir(parents=True, exist_ok=True)
shutil.copyfile(R / 'tools/project_work_items.py', snapshot / 'tools/project_work_items.py')
(snapshot / 'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
shutil.copyfile(R / 'ISSUES.md', snapshot / 'ISSUES.md')
for p in data['deliverables']:
    for ref in p['sources']:
        src, dst = R / ref, snapshot / ref; dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir(): dst.mkdir(parents=True, exist_ok=True)
        else: shutil.copyfile(src, dst)
checks = []
for args in [['--render'], []]:
    p = subprocess.run(['py', '-3', '-X', 'utf8', str(snapshot / 'tools/project_work_items.py'), *args], cwd=R, capture_output=True, text=True, encoding='utf8')
    assert p.returncode == 0, p.stdout + p.stderr; checks.append(p.stdout.strip())
old = (R / 'ISSUES.md').read_text(encoding='utf8'); generated = (snapshot / 'ISSUES.md').read_text(encoding='utf8')
versions = [old] + [subprocess.check_output(['git', 'show', v + ':ISSUES.md'], cwd=R).decode('utf8') for v in ['HEAD', '']]
issues = []
for prefix, index in [('| U-CAT |', 5), ('| U-CAT-05 -', 3)]:
    before = next(x for x in old.splitlines() if x.startswith(prefix)); assert note in next(x for x in generated.splitlines() if x.startswith(prefix))
    rows = [next(x for x in t.splitlines() if x.startswith(prefix)) for t in versions]
    if len(set(rows)) != 1:
        anchor = os.path.commonprefix(rows).rstrip(); assert len(anchor) > 60 and all(t.count(anchor) == 1 for t in versions)
        issues.append([anchor, anchor + note + ' '])
    else:
        cells = before.split('|'); cells[index] = cells[index].rstrip() + note + ' '; issues.append([before, '|'.join(cells)])
(H / 'checkpoint_board_validation.json').write_text(json.dumps({'official_isolated_render_and_validation': checks, 'foreign_statuses_and_rows_preserved': True}, indent=2) + '\n', encoding='utf8')
paths = [p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()]
spec = {'whole': paths, 'rows': [{'path': 'PROJECT_WORK_ITEMS.json', 'after': None, 'text': '', 'replace': repl},
                               {'path': 'ISSUES.md', 'after': None, 'text': '', 'replace': issues},
                               {'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-14 Codex Cataphract R115 CHECKPOINT:' + note}]}
(W / 'spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
(W / 'message.txt').write_text('art(cataphract): freeze approved source inputs for sprite production\n\nAudit fourteen actual native sources, preserve full motion and original hands.\nPrepare the corrected rest export with original curve supports, native snapshot\nfacings, transparent 3D masks and projected shadows. Complete package pending.\n\nAgent: Codex\n', encoding='utf8')
p = subprocess.run(['py', '-3', '-X', 'utf8', str(R / 'tools/git/rowcommit.py'), str(R), str(W / 'spec.json'), str(W / 'message.txt')], cwd=R, capture_output=True, text=True, encoding='utf8')
(W / 'stdout.txt').write_text(p.stdout, encoding='utf8'); (W / 'stderr.txt').write_text(p.stderr, encoding='utf8')
assert p.returncode == 0, p.stdout + p.stderr
print(p.stdout.strip())
