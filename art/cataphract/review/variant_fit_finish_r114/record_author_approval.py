"""Freeze the actual R114 shown verdict and update only owned delivery rows."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work/author_record'
W.mkdir(parents=True, exist_ok=True)
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
quote = "Excellent! That all looks fantastic. I think we're all set for in-game now"
scene = H / '_work/Cataphract_Left_Cuff_Round_Shield_R114A.blend'
assert sha(scene) == '3f2e72fba4062c57495ca05e4854e14c03881660440cd1b6d76396cafec97772'
names = ['fit_before_after.jpg', 'gilded_before_after.jpg', 'black_before_after.jpg',
         'yellow_white_exception_C.jpg']
approval = {
    'date': '2026-10-14', 'author_quote': quote,
    'status': '3D-APPROVED shown R114 corrections; proceed to sprite/in-game preparation',
    'candidate_commit': '29885f3293',
    'scene': scene.relative_to(R).as_posix(), 'scene_sha256': sha(scene),
    'shown_media': [{'path': (H / n).relative_to(R).as_posix(), 'sha256': sha(H / n)} for n in names],
    'material_recipe': {'path': (H / 'materials.py').relative_to(R).as_posix(),
                        'sha256': sha(H / 'materials.py')},
    'scope': 'Shown original-hand left scale cuff and round forearm fit, darker Black, Yellow-only white fixed gold heraldry, richer fire-gilded lamellar and matching gold helmet. Prior approved motions and other seven team settings retained.',
    'authorized_next': 'Prepare/export approved Cataphract and its reviewed appearance choices for in-game testing, including complete source coverage and correct routing.',
    'game_acceptance': 'PENDING; no updated sprite installation has occurred',
    'limits': 'Approval is of shown art. Transfer must preserve the actual native motion, physics, original fists and textures; a partial diagnostic pilot is not a complete unit.'
}
assert not (H / 'author_approval.json').exists()
(H / 'author_approval.json').write_text(json.dumps(approval, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
rules = read(H / 'appearance_rules.json')
assert rules['author_shader_verdict'] == 'PENDING'
rules['author_shader_verdict'] = '3D-APPROVED shown R114 corrections, 2026-10-14'
rules['author_approval'] = 'author_approval.json'
(H / 'appearance_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
with (H / 'README.md').open('a', encoding='utf8') as f:
    f.write('\n## Author verdict, 2026-10-14\n\n**3D-APPROVED shown R114 corrections.** “' + quote + '”\n'
            'Exact candidate, material recipe and four shown media are frozen in author_approval.json. '
            'This supersedes the pending verdict above. Continue approved-source sprite and variant integration; '
            'no updated sprites have yet been installed and game acceptance remains pending.\n')

note = (' 2026-10-14 R114 shown corrections 3D-APPROVED: author Excellent, all looks fantastic, ready for in-game. '
        'art/cataphract/review/variant_fit_finish_r114/author_approval.json freezes native3f2e72fb, materials.py and four shown comparisons. '
        'Approved left cuff/round forearm fit, darker Black, Yellow-only white gold heraldry, richer gilded lamellar and matching helmet; '
        'original fists/actions/physics and other7 team settings retained. Proceed to complete native-source export and variant/owner-color routing. '
        'Production sprites, installation and author live-game acceptance remain pending; diagnostic walk pilot is not installable as a complete unit.')
data = read(R / 'PROJECT_WORK_ITEMS.json')
parent = next(p for p in data['deliverables'] if p['id'] == 'U-CAT')
versions = [data] + [json.loads(subprocess.check_output(['git', 'show', v + ':PROJECT_WORK_ITEMS.json'], cwd=R).decode('utf8')) for v in ['HEAD', '']]
repl = []
for obj, key in [(parent, 'current_parts')] + [(p, 'evidence') for p in parent['items'] if p['id'] in ['U-CAT-01', 'U-CAT-03', 'U-CAT-05']]:
    old = obj[key]
    for d in versions:
        p = next(p for p in d['deliverables'] if p['id'] == 'U-CAT')
        target = p if obj is parent else next(x for x in p['items'] if x['id'] == obj['id'])
        assert target[key] == old, ('Inspect concurrent owned-row changes', obj['id'])
    obj[key] = old + note
    repl.append([json.dumps(old, ensure_ascii=False), json.dumps(obj[key], ensure_ascii=False)])
snapshot = W / 'board_snapshot'
(snapshot / 'tools').mkdir(parents=True, exist_ok=True)
shutil.copyfile(R / 'tools/project_work_items.py', snapshot / 'tools/project_work_items.py')
(snapshot / 'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
shutil.copyfile(R / 'ISSUES.md', snapshot / 'ISSUES.md')
for p in data['deliverables']:
    for ref in p['sources']:
        src, dst = R / ref, snapshot / ref
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir(): dst.mkdir(parents=True, exist_ok=True)
        else: shutil.copyfile(src, dst)
checks = []
for args in [['--render'], []]:
    p = subprocess.run(['py', '-3', '-X', 'utf8', str(snapshot / 'tools/project_work_items.py'), *args], cwd=R, capture_output=True, text=True, encoding='utf8')
    assert p.returncode == 0, p.stdout + p.stderr
    checks.append(p.stdout.strip())
old = (R / 'ISSUES.md').read_text(encoding='utf8')
rendered = (snapshot / 'ISSUES.md').read_text(encoding='utf8')
versions = [old] + [subprocess.check_output(['git', 'show', v + ':ISSUES.md'], cwd=R).decode('utf8') for v in ['HEAD', '']]
issues = []
for prefix, index in [('| U-CAT |', 5), ('| U-CAT-01 -', 3), ('| U-CAT-03 -', 3), ('| U-CAT-05 -', 3)]:
    before = next(x for x in old.splitlines() if x.startswith(prefix))
    assert note in next(x for x in rendered.splitlines() if x.startswith(prefix))
    rows = [next(x for x in t.splitlines() if x.startswith(prefix)) for t in versions]
    if len(set(rows)) != 1:
        anchor = os.path.commonprefix(rows).rstrip()
        assert len(anchor) > len(prefix) + 40 and all(t.count(anchor) == 1 for t in versions)
        issues.append([anchor, anchor + note + ' '])
    else:
        cells = before.split('|'); cells[index] = cells[index].rstrip() + note + ' '
        issues.append([before, '|'.join(cells)])
(H / 'author_board_validation.json').write_text(json.dumps({'official_isolated_render_and_validation': checks, 'statuses_and_foreign_rows_preserved': True}, indent=2) + '\n', encoding='utf8')
claim = next(x for x in (R / 'WORK_LOG.md').read_text(encoding='utf8').splitlines() if x.startswith('2026-10-14 Codex CLAIM Cataphract R114 author approval and R115'))
row = '| R114 shown corrections author verdict | 3D-APPROVED shown2026-10-14 | art/cataphract/review/variant_fit_finish_r114/author_approval.json | Author Excellent, all fantastic; original-hand cuff/round fit, Black/Yellow exceptions and gilding accepted | Proceed to sprites/in-game preparation; installation/live acceptance pending |'
spec = {'whole': ['art/cataphract/review/variant_fit_finish_r114/' + n for n in ['record_author_approval.py', 'author_approval.json', 'appearance_rules.json', 'author_board_validation.json', 'README.md']],
        'rows': [{'path': 'PROJECT_WORK_ITEMS.json', 'after': None, 'text': '', 'replace': repl},
                 {'path': 'ISSUES.md', 'after': None, 'text': '', 'replace': issues},
                 {'path': 'art/cataphract/APPROVALS.md', 'after': None, 'text': row},
                 {'path': 'WORK_LOG.md', 'after': None, 'text': claim},
                 {'path': 'WORK_LOG.md', 'after': None, 'text': '2026-10-14 Codex AUTHOR VERDICT R114:' + note}]}
(W / 'spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
(W / 'message.txt').write_text('art(cataphract): record R114 approval for in-game preparation\n\nFreeze the actual shown art verdict, native fitting and shader recipe.\nKeep export, installation and live acceptance distinct and preserve shared rows.\n\nAgent: Codex\n', encoding='utf8')
p = subprocess.run(['py', '-3', '-X', 'utf8', str(R / 'tools/git/rowcommit.py'), str(R), str(W / 'spec.json'), str(W / 'message.txt')], cwd=R, capture_output=True, text=True, encoding='utf8')
(W / 'stdout.txt').write_text(p.stdout, encoding='utf8'); (W / 'stderr.txt').write_text(p.stderr, encoding='utf8')
assert p.returncode == 0, p.stdout + p.stderr
print(p.stdout.strip())
