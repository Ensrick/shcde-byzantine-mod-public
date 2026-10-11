"""Finish an inspected static review: verify frozen inputs, archive, record scope.

Run once with the bundled Python. Does not run Blender or touch installation.
The manual observations below refer to the twelve canonical native PNGs opened
by the parent and the independent reviewer; hashes bind them to that exact scene.
"""
from pathlib import Path
import copy
import hashlib
import json
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ART = HERE.parent
REPO = HERE.parents[2]
SHARED = REPO.parent / 'shcde-byzantine-mod'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def write(name, value):
    path = HERE / name
    assert not path.exists(), f'Refusing to replace evidence: {path}'
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


scene = read('scene_receipt.json')
render = read('render_receipt.json')
independent = read('review_audit/SAVED_NATIVE_REVIEW.json')
frozen_path = HERE / 'pose_audit/collar_audit/review_manifest.json'
frozen = json.loads(frozen_path.read_text(encoding='utf-8'))

assert scene['saved_and_reopened']
assert scene['ten_palette_sets_verified_after_reopen']
assert not scene['installed']
assert sha(scene['scene']) == scene['scene_sha256'] == render['scene_sha256'] == independent['scene_sha256']
assert sha(scene['source_scene']) == scene['source_sha256'] == frozen['r92_scene_sha256']
assert sha(HERE / 'render_receipt.json') == independent['render_receipt_sha256']
assert independent['all_final_images_opened']
assert independent['overall_static_verdict'] == 'PASS_REPORTED_HEAD_NECK_STATIC_DEFECTS'
assert all(row['status'] == 'PASS' for row in independent['defects'])
assert len(render['images']) == 12
assert {row['key'] for row in render['images']} == {row['key'] for row in independent['images']}
assert all(row['independently_opened'] for row in independent['images'])
independent_images = {row['key']: row for row in independent['images']}
for row in render['images']:
    assert sha(row['path']) == row['sha256'] == independent_images[row['key']]['sha256']
    assert Path(row['path']).resolve() == Path(independent_images[row['key']]['path']).resolve()
verified_dependencies = []
for row in frozen['owned_frozen_files']:
    assert sha(row['path']) == row['sha256']
    assert Path(row['path']).stat().st_size == row['bytes']
    verified_dependencies.append({key: row[key] for key in ['path', 'sha256', 'bytes']})

observations = [
    {'issue': 'Rear head opening', 'verdict': 'PASS_STATIC',
     'evidence': 'Uncovered back and posterior-quarter show a complete rounded skull and connected nape. Hair is not used to conceal a missing surface.'},
    {'issue': 'Head projected forward and long neck', 'verdict': 'PASS_STATIC',
     'evidence': 'Opposite uncovered profiles and whole mounted side show the upright head seated above the original armor, with the lower neck inside its actual collar.'},
    {'issue': 'Skin bib or side tongue at the collar', 'verdict': 'PASS_STATIC',
     'evidence': 'Front, opposite profiles and posterior-quarter show the fitted source cut ending beneath the collar without a protruding skin flap.'},
    {'issue': 'Posterior neck shading seam', 'verdict': 'PASS_STATIC',
     'evidence': 'Back, opposite profiles and posterior-quarter no longer show the hard horizontal shading band. The original skin color, face and texture detail remain.'},
    {'issue': 'Dressed helmet clearance and seat', 'verdict': 'PASS_STATIC',
     'evidence': 'All five replacement dressed angles include the full helmet peak and show a coherent helmet/head/neck fit. Full-kit evaluated surface checks are recorded separately.'},
    {'issue': 'Collateral changes', 'verdict': 'PASS_SCOPED_PRESERVATION',
     'evidence': 'Saved/reopened native guards preserve other mesh geometry, original rest rigs, actions, material graphs, packed images, finger bases and equipment attachment states within the declared exceptions.'},
]
review = {
    'scene': scene['scene'], 'scene_sha256': scene['scene_sha256'],
    'render_receipt_sha256': sha(HERE / 'render_receipt.json'),
    'independent_review_sha256': sha(HERE / 'review_audit/SAVED_NATIVE_REVIEW.json'),
    'root_opened_all_12_canonical_native_images': True,
    'images': [dict(row, root_opened=True) for row in render['images']],
    'observations': observations,
    'frozen_helper_manifest_sha256': sha(frozen_path),
    'verified_frozen_dependencies': verified_dependencies,
    'saved_native_protection': scene['protected'],
    'scope': 'Static repair of author-rejected head/neck defects on the complete scale outfit. No animation, all-variant or game approval implied.',
    'author_review': 'pending',
    'remaining': ['Motion carrier adaptation', 'All-action garment clearance',
                  'Full finish/horse/loadout/team gallery', 'Mounted bow bank audit',
                  'Sprite export', 'Game integration and in-game QA'],
    'process_changes': ['Verify actual evaluated scalp coverage with armor hidden',
                        'Recover source anatomy instead of extending guessed neck geometry',
                        'Label protected and editable vertices, joints and normal corners',
                        'Check the complete collar boundary, not a nearest point',
                        'Check decoded evaluated normals and actual linked materials',
                        'Fit framing to actual full kit before opening every final image',
                        'Require an independent complaint-specific review tied to hashes'],
    'installed': False,
}
write('review_receipt.json', review)

archive = Path('C:/Users/danjo/Downloads/Mameluke_R93_Head_Neck_Review.zip')
assert not archive.exists(), f'Refusing to overwrite backup: {archive}'
files = [(path, 'review/' + path.relative_to(HERE).as_posix())
         for path in HERE.rglob('*')
         if path.is_file() and '_work' not in path.parts and '__pycache__' not in path.parts
         and path.name != 'package_receipt.json']
files.append((Path(scene['scene']), 'native/' + Path(scene['scene']).name))
files.extend((Path(row['path']), 'proof/' + row['key'] + '.png') for row in render['images'])
assert len({name for _, name in files}) == len(files)
manifest = [{'path': name, 'sha256': sha(path), 'bytes': path.stat().st_size} for path, name in files]
with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=4) as container:
    for path, name in files:
        container.write(path, name)
    container.writestr('MANIFEST.json', json.dumps({
        'scene_sha256': scene['scene_sha256'], 'files': manifest,
        'author_review': 'pending', 'installed': False,
        'scope': 'Private static native review backup. Inherited licenses remain. Not a public redistribution or standalone reproduction input bundle.'
    }, indent=2))
with zipfile.ZipFile(archive) as container:
    assert container.testzip() is None
    assert len(container.infolist()) == len(manifest) + 1
    for row in manifest:
        with container.open(row['path']) as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256']
write('package_receipt.json', {
    'archive': str(archive), 'sha256': sha(archive), 'bytes': archive.stat().st_size,
    'entries': len(manifest) + 1, 'all_member_crc_sha_verified': True,
    'scene_sha256': scene['scene_sha256'], 'author_review': 'pending', 'installed': False,
})

line = (
    '2026-10-11 Sol R93 MAMELUKE HEAD/NECK STATIC REVIEW: R92 rejected native/commit9b514ce2/ZIP preserved. '
    'Restored158 missing scalp vertices by disabling obsolete R26 Mask; restored original neck geometry, '
    'recovered81 authored source neck vertices and upright native head/neck pose. Actual labeled lower neck '
    'fitted inside original collar with dense34-edge/306-sample checks; neck/nape normal fan corrected '
    'without changing shaders/images or protected face/scalp normals. Complete proportional helmet/wrap '
    'fit has zero reported head/eye crossings. Saved and reopened native preserves122 other meshes, '
    '3 rest rigs,24 original actions,269 material graphs,97 packed images and146 attachment states '
    'within declared exceptions; ten palette registries checked. All12 canonical native images opened '
    'by root and independent reviewer; reported static head/neck defects pass. Fully framed dressed '
    'proof replaces cropped v1 views; failure evidence retained. Native ' + scene['scene_sha256'] + '. '
    'Verified Downloads Mameluke_R93_Head_Neck_Review.zip; receipt art/mameluke/design_r93/review_receipt.json. '
    'Author approval, motion carrier adaptation/all-action clearance, full variant/team/horse gallery, '
    'mounted bow bank, sprites/export/runtime/game remain OPEN. Old actions are retained, not connected '
    'or revalidated on this separate static carrier. No shared Cataphract modification, install, game, '
    'Steam or desktop control.'
)


def append_owned(path):
    raw = path.read_text(encoding='utf-8')
    assert line not in raw
    assert path.read_text(encoding='utf-8') == raw
    with path.open('a', encoding='utf-8', newline='') as stream:
        stream.write('\n' + line + '\n')


for name in ['TRACKER.md', 'DESIGN.md', 'CODEX_HANDOFF_2026-10-07.md']:
    append_owned(ART / name)
append_owned(SHARED / 'WORK_LOG.md')
board = SHARED / 'PROJECT_WORK_ITEMS.json'
raw = board.read_bytes().decode('utf-8')
before = json.loads(raw)
parent = next(row for row in before['deliverables'] if row['id'] == 'X-MAMELUKE')
item = next(row for row in parent['items'] if row['id'] == 'X-MAMELUKE-01')
assert line not in item['evidence']
start = raw.index('"id": "X-MAMELUKE-01"')
position = raw.index('"evidence": ', start) + len('"evidence": ')
old, length = json.JSONDecoder().raw_decode(raw[position:])
assert old == item['evidence']
new = raw[:position] + json.dumps(old + ' ' + line, ensure_ascii=False) + raw[position + length:]
expected = copy.deepcopy(before)
next(row for row in next(row for row in expected['deliverables']
                        if row['id'] == 'X-MAMELUKE')['items']
     if row['id'] == 'X-MAMELUKE-01')['evidence'] += ' ' + line
assert json.loads(new) == expected
assert board.read_bytes().decode('utf-8') == raw
board.write_bytes(new.encode('utf-8'))
for arguments in [['--render'], []]:
    result = subprocess.run([sys.executable, '-X', 'utf8', str(SHARED / 'tools/project_work_items.py')] + arguments,
                            cwd=SHARED, check=True, capture_output=True, text=True, encoding='utf-8')
    print(result.stdout.strip()[-1800:])
print(json.dumps({'verified_backup': str(archive), 'entries': len(manifest) + 1,
                  'frozen_dependencies': len(verified_dependencies),
                  'static_review': 'complete; author acceptance pending'}, indent=2))
