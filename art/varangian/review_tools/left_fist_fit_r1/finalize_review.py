"""Record inspected static fist candidate; commit only owned helpers/ledger rows."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[4]
H = ROOT / 'art/varangian/review_tools/left_fist_fit_r1'
O = ROOT / 'art/varangian/review/left_fist_fit_r1'
PY = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def head_text(path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + path]).decode('utf-8')


manifest = json.loads((O / 'manifest_b.json').read_text())
media = json.loads((H / 'MEDIA_B_RECEIPT.json').read_text())
baseline = ROOT / 'art/varangian/review/sword_adjustment_idles_r2/shield/candidate.blend'
assert sha(baseline) == '2d719adb2788e69e3d64007c26739f660e1ab69c0529a075a1f9e1ed4cb7f183'
assert sha(O / 'candidate.blend') == manifest['source_sha256']
assert sha(O / 'candidate_b.blend') == manifest['candidate_sha256'] == media['candidate_sha256']
for row in media['comparisons']:
    assert sha(O / row['file']) == row['sha256']
assert len(manifest['rows']) == 5
assert all(row['candidate_bracer_contacts'] == 0 and row['original_digit_basis_error'] == 0 for row in manifest['rows'])
save(H / 'VISUAL_REVIEW.json', {
    'date': '2026-10-10', 'reviewer': 'Sol (Codex)',
    'state': 'STATIC_LEFT_FIST_PREVIEW_AUTHOR_PENDING',
    'opened_and_inspected': media['comparisons'],
    'coverage': 'All three matched original/B comparison images, six native pose-zero closeups. No complete motion inspection claimed.',
    'observations': [
        'Original glove has missing surfaces and folds back into bracer.',
        'B has continuous visible glove/fingers; original finger curl retained.',
        'B fist follows forearm at cuff without the original folded-back appearance or visible bracer cutting through fist.',
        'Opposite bracer at edge of side diagnostic belongs to unchanged existing outfit.',
        'Shield hidden for these static fist diagnostics; support fitting remains unresolved.'
    ],
    'author_verdict': 'PENDING', 'candidate_sha256': manifest['candidate_sha256']
})
evidence_paths = [baseline, O / 'candidate.blend', O / 'candidate_b.blend']
evidence_paths += [p for p in O.rglob('*') if p.is_file() and p.suffix in ('.json', '.log', '.err', '.png', '.jpg')]
evidence_paths += [H / name for name in ('FAILED_BASELINE.json', 'MASK_ONLY_CHECKPOINT.json', 'SOURCE_REFERENCE.json', 'PRODUCTION_PATH.json', 'MEDIA_RECEIPT.json', 'MEDIA_B_RECEIPT.json', 'VISUAL_REVIEW.json')]
save(H / 'REVIEW_RECEIPT.json', {
    'state': 'STATIC_FIST_ONLY_PROPOSED',
    'evidence': [{'path': str(p.relative_to(ROOT)).replace('\\', '/'), 'sha256': sha(p)} for p in evidence_paths],
    'checks': '194 left visibility entries restored; original glove topology/skin retained. B native whole-left-hand rotation preserves original digit basis, wrist position and protected equipment/bones. Five reopened saved phases: 149 original hand/bracer surface pairs to zero; 1018 pure hand vertices retain local skin within 3.8e-7m.',
    'visual': 'Three matched native closeup comparisons actually opened and inspected; pose zero only.',
    'limits': manifest['limits'] + [
        'Mask restoration can be overwritten by future wear_armour rebuild; freeze/read back corrected group or reapply after rebuild. Shared gear recipe unchanged.',
        'No shader/image pixel preservation certificate, continuous collision/containment, clinical joint profile or complete motion quality claim.',
        'Original rejected idle source and partial mask-only checkpoint preserved; approved scenes remain unchanged.'
    ],
    'author_verdict': 'PENDING', 'shield_support': 'OPEN', 'separate_weighted_idles': 'OPEN'
})
with (H / 'INCIDENT.md').open('a', encoding='utf-8') as stream:
    stream.write('\nB static result: all three matched native before/after comparisons inspected. Visible glove surface is complete and fist follows forearm without folding back into bracer. Five saved diagnostic phases preserve original finger basis/hand-local skin and protected bones/equipment; selected hand/bracer surface pairs decrease149 to0. Candidate B is PROPOSED, author verdict pending. A remains a frozen partial checkpoint; no complete motion, shield support, cloth, export/install/game correction claimed. Future armor rebuild mask overwrite remains a promotion limit in REVIEW_RECEIPT.json.\n')
with (H / 'README.md').open('a', encoding='utf-8') as stream:
    stream.write('\nFinal static review: all three B matched native comparison images inspected, with visible complete glove and aligned wrist. VISUAL_REVIEW.json records actual coverage; REVIEW_RECEIPT.json freezes source/check/media evidence and limits. Candidate B is pending author review. Shield fitting and new weighted idles remain next/open.\n')

claim = next(line for line in head_text('WORK_LOG.md').splitlines() if line.startswith('2026-10-10 Sol CLAIM: left fist correction prioritized'))
result = '2026-10-10 Sol COMPLETE STATIC FIST PREVIEW: author priority mainly fist. Left clothing mask removed194 original hand vertices; restored without mesh/finger warp, partial A preserved. Separate B whole-left-hand quaternion aligns wrist while original finger curl/right hand/weapon/equipment preserved. Five saved phases retain1018 hand-local skin vertices and reduce actual hand/bracer surface pairs149 to0; all three native original/B closeup comparisons inspected and hash-pinned. Candidate32538dd2658fad7ddfe30900e8806b10313f1cd86539d2fa129ce95db63d6d6c PROPOSED author pending,8/9 approvals unchanged. Shield support/new weighted idles, full motion/cloth and future armor-rebuild mask persistence remain open. Owned left_fist_fit_r1 receipts/incident/recipes; no approved scene/export/install/runtime/game change.'
checkpath = 'art/varangian/CHECKLIST_SWORD_SHIELD.md'
idle = next(line for line in head_text(checkpath).splitlines() if line.startswith('| 2 | Idle |'))
updated_idle = '| 2 | Idle | B3 guard with breathing | [Relaxed R1](review_tools/sword_relaxed_idle_r1/README.md) pending; both [separate adjustment R2](review_tools/sword_adjustment_idles_r2/README.md) motions rejected. [Actual shield investigation](review_tools/sword_weighted_idles_r3/README.md): no visible support hardware. [Left fist B](review_tools/left_fist_fit_r1/README.md): original glove surface restored and whole left wrist aligned, three static matched angles self-inspected; original finger curl/right hand preserved | R2 both REJECTED2026-10-10: weighty natural motion and physical shield fitting required. Fist B PROPOSED, author pending;8/9 motion approvals retained | Review fist, fit actual shield support, rebuild two separate load-bearing adjustments; alert remains later | [ ] |'
workpath = 'PROJECT_WORK_ITEMS.json'
items = json.loads(head_text(workpath))


def find(value):
    if isinstance(value, dict):
        if value.get('id') == 'U-VAR-01':
            return value
        for child in value.values():
            result = find(child)
            if result is not None:
                return result
    elif isinstance(value, list):
        for child in value:
            result = find(child)
            if result is not None:
                return result


item = find(items)
assert item is not None
old = item['evidence']
new = old + ' October10 left fist B static preview:194 masked original glove vertices restored; native whole-left-hand wrist alignment preserves original finger curl/right hand/equipment. Five saved diagnostic phases reduce selected hand/bracer pairs149 to0; three matched native closeup comparisons self-inspected. Candidate32538dd2658fad7ddfe30900e8806b10313f1cd86539d2fa129ce95db63d6d6c PROPOSED author pending; original rejected R2 and partial A preserved. Shield support/new weighted idles/full motion/cloth/export/install remain open,8/9 unchanged. Exact evidence and armor-rebuild mask limitation in art/varangian/review_tools/left_fist_fit_r1/REVIEW_RECEIPT.json.'
approval = '| Sword/shield left fist B static fitting | PROPOSED2026-10-10, author verdict pending | ' + manifest['candidate_sha256'] + ' | review_tools/left_fist_fit_r1; three matched native closeup angles inspected, five saved diagnostic phases |194 original mask vertices restored, whole left wrist aligned; original finger curl/right hand retained. Shield support and rejected idles OPEN; no complete-motion approval |'
whole = [str(p.relative_to(ROOT)).replace('\\', '/') for p in H.rglob('*') if p.is_file() and p.suffix in ('.py', '.json', '.md')]
spec = {'whole': whole, 'rows': [
    {'path': 'WORK_LOG.md', 'text': '', 'replace': [[claim, result]]},
    {'path': checkpath, 'text': '', 'replace': [[idle, updated_idle]]},
    {'path': workpath, 'text': '', 'replace': [[json.dumps(old, ensure_ascii=False), json.dumps(new, ensure_ascii=False)]]},
    {'path': 'art/varangian/APPROVALS.md', 'after': None, 'text': approval}
]}
tmp = Path(tempfile.mkdtemp(prefix='varangian-fist-review-'))
save(tmp / 'spec.json', spec)
(tmp / 'message.txt').write_text('fix(varangian): restore left glove and align fist for review\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
subprocess.run([PY, str(ROOT / 'tools/git/rowcommit.py'), str(ROOT), str(tmp / 'spec.json'), str(tmp / 'message.txt')], check=True)
print('STATIC_FIST_REVIEW_RECORDED')
