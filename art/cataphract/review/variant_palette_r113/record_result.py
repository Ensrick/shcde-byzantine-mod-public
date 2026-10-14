"""Commit owned static review and only exact Cataphract variant delivery rows."""
from pathlib import Path
import json, subprocess, shutil, os

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work/delivery_record'
W.mkdir(parents=True, exist_ok=True)
read = lambda p: json.loads(p.read_text(encoding='utf8'))
assert read(H / 'self_review.json')['status'] == 'SELF-REVIEWED; AUTHOR VERDICT PENDING'
assert read(H / 'backup_manifest.json')['all_entries_read_back']
note = (' 2026-10-14 R113 Cataphract static palette/variant review PROPOSED author review: '
        'art/cataphract/review/variant_palette_r113/README.md, VARIANT_REVIEW.md, '
        'verification.json and self_review.json.23 gear designs (9 teardrop/7 small round/'
        '7 retained triangles) in all8 native team colors; lamellar/full original scale '
        'steel/fire-gilded with matching horse armor.35 native beauty/model-mask pairs '
        'have raw alpha error0; composed PNG alpha and opaque unmasked pixels exact. '
        'All9 sheets and2 opposite native armor views opened and self-reviewed; '
        'R111 actor/R108 helmet, original rigs/fists/UVs/shaders/physics and23 libraries '
        'unchanged; verified private review/raw/harness/log backup. Exact production-source '
        'state harness passes:56 recruits,48steel/8gold,14 per4coded coat,28 per weapon, '
        'one gold per coat/weapon combo. Shield/style fields absent; six-coat integration '
        'and fresh weighted-bag ordering still needed (current gold phase repeats per56). '
        'Triangle/current-actor whole actions, all-loadout export/routing and author/game '
        'acceptance remain OPEN. No runtime, source scene, sprite bank or install changes.')

data = read(R / 'PROJECT_WORK_ITEMS.json')
parent = next(x for x in data['deliverables'] if x['id'] == 'U-CAT')
child = next(x for x in parent['items'] if x['id'] == 'U-CAT-03')
versions = [data] + [json.loads(subprocess.check_output(
    ['git', 'show', v + ':PROJECT_WORK_ITEMS.json'], cwd=R).decode('utf8')) for v in ['HEAD', '']]
replacements = []
for obj, key in [(parent, 'current_parts'), (child, 'evidence')]:
    old = obj[key]
    assert note not in old
    for version in versions:
        p = next(x for x in version['deliverables'] if x['id'] == 'U-CAT')
        v = p if obj is parent else next(x for x in p['items'] if x['id'] == 'U-CAT-03')
        assert v[key] == old, 'Shared owned evidence changed: inspect before row commit'
    obj[key] = old + note
    replacements.append([json.dumps(old, ensure_ascii=False), json.dumps(obj[key], ensure_ascii=False)])

# Run the official render/validator on an isolated board copy, not shared ledgers.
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
    p = subprocess.run(['py', '-3', '-X', 'utf8', str(snapshot / 'tools/project_work_items.py'), *args],
                       cwd=R, capture_output=True, text=True, encoding='utf8')
    assert p.returncode == 0, p.stdout + p.stderr
    checks.append(p.stdout.strip())

old = (R / 'ISSUES.md').read_text(encoding='utf8')
rendered = (snapshot / 'ISSUES.md').read_text(encoding='utf8')
issues = []
versions_text = [old] + [subprocess.check_output(['git', 'show', v + ':ISSUES.md'], cwd=R).decode('utf8')
                         for v in ['HEAD', '']]
for prefix, index in [('| U-CAT |', 5), ('| U-CAT-03 -', 3)]:
    before = next(x for x in old.splitlines() if x.startswith(prefix))
    assert note in next(x for x in rendered.splitlines() if x.startswith(prefix))
    rows = [next(x for x in t.splitlines() if x.startswith(prefix)) for t in versions_text]
    if len(set(rows)) != 1:
        # Markdown contains another owner's expanded working-only evidence.
        # Add only our note at the unique shared prefix, retaining each version's
        # own status, text and foreign changes rather than publishing its whole row.
        anchor = os.path.commonprefix(rows).rstrip()
        assert len(anchor) > len(prefix) + 40
        assert all(t.count(anchor) == 1 for t in versions_text)
        issues.append([anchor, anchor + note + ' '])
        continue
    cells = before.split('|')
    cells[index] = cells[index].rstrip() + note + ' '
    issues.append([before, '|'.join(cells)])
(H / 'delivery_board_checks.json').write_text(json.dumps({
    'official_isolated_render_and_validation': checks, 'shared_rows': ['U-CAT', 'U-CAT-03'],
    'all_statuses_and_foreign_rows_preserved': True}, indent=2) + '\n', encoding='utf8')

claim = next(x for x in (R / 'WORK_LOG.md').read_text(encoding='utf8').splitlines()
             if x.startswith('2026-10-13 Codex CLAIM Cataphract R113'))
row = ('| R113 shields/team palette and armor finishes | PROPOSED static author review2026-10-14 | '
       'art/cataphract/review/variant_palette_r113/README.md; VARIANT_REVIEW.md; '
       'verification.json; self_review.json |23 shields x8 native teams and4 armor/finish '
       'assemblies on unchanged approved current actor; exact-source56-recruit quotas pass | '
       'No new author verdict, whole-action variant approval, sprite export, runtime routing or install |')
spec = {'whole': [p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file()],
        'rows': [{'path': 'PROJECT_WORK_ITEMS.json', 'after': None, 'text': '', 'replace': replacements},
                 {'path': 'ISSUES.md', 'after': None, 'text': '', 'replace': issues},
                 {'path': 'WORK_LOG.md', 'after': None, 'text': claim},
                 {'path': 'WORK_LOG.md', 'after': None,
                  'text': '2026-10-14 Codex Cataphract R113 RESULT / claim released:' + note},
                 {'path': 'art/cataphract/APPROVALS.md', 'after': None, 'text': row}]}
(W / 'spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
(W / 'message.txt').write_text(
    'art(cataphract): review every shield palette and both armor finishes\n\n'
    'Preserve23 original gear libraries and the approved current native actor.\n'
    'Render lit textured beauty plus native model-authored team masks and compare\n'
    'lamellar/full scale with steel/gilded rider and horse armor. Read back nine\n'
    'sheets, verify alpha/fixed-art preservation and inspect actual native views.\n'
    'Audit exact production-source56-recruit selection in an isolated harness.\n'
    'Document missing shield/style/six-coat axes and fresh-bag ordering difference.\n'
    'Keep whole-action, author, export/runtime and installed acceptance separate.\n'
    'No native scene, animation, game, runtime or deployment changes.\n\nAgent: Codex\n', encoding='utf8')
p = subprocess.run(['py', '-3', '-X', 'utf8', str(R / 'tools/git/rowcommit.py'),
                    str(R), str(W / 'spec.json'), str(W / 'message.txt')],
                   cwd=R, capture_output=True, text=True, encoding='utf8')
(W / 'last_stdout.txt').write_text(p.stdout, encoding='utf8')
(W / 'last_stderr.txt').write_text(p.stderr, encoding='utf8')
assert p.returncode == 0, p.stdout + p.stderr
print(p.stdout.strip())
