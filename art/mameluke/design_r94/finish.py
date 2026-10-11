"""Verify inspected palette proofs, back up private native, update owned rows."""
from pathlib import Path
import copy, hashlib, json, shutil, subprocess, sys, zipfile

HERE = Path(__file__).resolve().parent
ART = HERE.parent
REPO = HERE.parents[2]
SHARED = REPO.parent/'shcde-byzantine-mod'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(name):
    return json.loads((HERE/name).read_text(encoding='utf-8'))


def write(name, value):
    path = HERE/name
    assert not path.exists(), f'Preserve prior evidence: {path}'
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


scene, render, media = read('scene_receipt.json'), read('render_receipt.json'), read('media_receipt.json')
independent = read('review_audit/independent_static_review.json')
assert sha(scene['scene']) == scene['scene_sha256'] == render['scene_sha256'] == media['scene_sha256'] == independent['scene_sha256']
assert sha(scene['source_scene']) == scene['source_sha256']
assert scene['saved_and_reopened'] and not scene['installed']
assert len(scene['effective_slots_checked']) == 10
assert all(len(rows)==20 for rows in scene['effective_slots_checked'].values())
assert len(render['images']) == 36
assert independent['all_final_images_opened']
assert independent['overall_static_verdict'] == 'PASS_STATIC_COLOR_TRIM_REVIEW'
opened = {(row['key'],row['view']):row for row in independent['images']}
assert len(opened)==36 and all(row['independently_opened'] for row in opened.values())
for row in render['images']:
    assert sha(row['path']) == row['sha256'] == opened[row['key'],row['view']]['sha256']
for row in media['outputs']:
    assert sha(row['path']) == row['sha256']
write('review_receipt.json', dict(scene_sha256=scene['scene_sha256'],
    source_sha256=scene['source_sha256'], all36_native_images_opened_by_root=True,
    all13_comparison_sheets_opened_by_root=True, local_gallery_source_inspected_by_root=True,
    independent_review_sha256=sha(HERE/'review_audit/independent_static_review.json'),
    observations=[
        'All five established finish families are distinct on rider/horse metal, helmet and shield field.',
        'Gold/silver ornament and edging sets remain distinct; eagle relief, crown alternation and matched scabbard/hilt retained.',
        'Original textured wear/roughness detail remains visible; nonmetal leather, red sash/wrap and fabric retained.',
        'Accepted head/neck shape is stable across sets and opposite ruddy views; no geometry or pose edits.',
        'Native-density proofs retain the metal/cloth silhouettes and visible trim; they are color checks, not game sprites.',
    ], preserved=scene['preserved'],
    native_images=[dict(row,root_opened=True) for row in render['images']],
    author_review='pending', remaining=['Motion carrier adaptation', 'All-action garment clearance',
        'Other team/horse/loadout combinations', 'Mounted bow bank audit', 'Sprite export', 'Game integration and QA'],
    installed=False))

# Copy a convenient local gallery without restricted source bow data. Only its
# rendered image appears here. No browser/server/desktop launch is needed.
downloads = Path('C:/Users/danjo/Downloads/Mameluke_R94_Color_Review')
assert not downloads.exists()
downloads.mkdir()
for name in ['native_palettes','review']:
    shutil.copytree(Path(scene['scene']).parent/name, downloads/name)
shutil.copy2(HERE/'README.md', downloads/'README.md')
gallery_manifest=[]
for path in sorted(downloads.rglob('*')):
    if path.is_file():
        gallery_manifest.append(dict(path=path.relative_to(downloads).as_posix(), sha256=sha(path), bytes=path.stat().st_size))
for row in gallery_manifest:
    assert sha(downloads/row['path']) == row['sha256']
write('gallery_receipt.json', dict(directory=str(downloads), gallery=str(downloads/'review/index.html'),
    files=gallery_manifest, copied_member_hashes_verified=True, scene_sha256=scene['scene_sha256']))

archive = Path('C:/Users/danjo/Downloads/Mameluke_R94_Scale_Colors_And_Trims.zip')
assert not archive.exists()
files = [(path,'recipe/'+path.relative_to(HERE).as_posix()) for path in HERE.rglob('*')
         if path.is_file() and '_work' not in path.parts and '__pycache__' not in path.parts
         and path.name != 'package_receipt.json']
files.append((Path(scene['scene']),'native/'+Path(scene['scene']).name))
files += [(path,'gallery/'+path.relative_to(downloads).as_posix()) for path in downloads.rglob('*') if path.is_file()]
manifest = [dict(path=name,sha256=sha(path),bytes=path.stat().st_size) for path,name in files]
assert len({row['path'] for row in manifest}) == len(manifest)
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as container:
    for path,name in files:
        container.write(path,name)
    container.writestr('MANIFEST.json',json.dumps(dict(scene_sha256=scene['scene_sha256'],files=manifest,
        scope='Private static native review backup; inherited licenses remain. Detailed bow source excluded. No runtime or public redistribution.',
        author_review='pending',installed=False),indent=2))
with zipfile.ZipFile(archive) as container:
    assert container.testzip() is None
    for row in manifest:
        with container.open(row['path']) as stream:
            assert hashlib.file_digest(stream,'sha256').hexdigest()==row['sha256']
write('package_receipt.json',dict(archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,
    entries=len(manifest)+1,all_member_crc_sha_verified=True,scene_sha256=scene['scene_sha256'],author_review='pending',installed=False))

line = ('2026-10-11 Sol R94 CORRECTED MAMELUKE SCALE COLOR/TRIM REVIEW: R93 shown static head/neck repair accepted to proceed '
    '(author Good enough); art/mameluke/design_r93/author_approval.json. Existing warm/blue-grey/dark-ruddy/muted-brass/charcoal '
    'finish families each with R41 gold/silver trim prepared on exact R93 anatomy;20 effective mesh/curve bindings per set '
    'including complete rider, matching horse/underlap, helmet/crown, shield/eagles, edging, matched hilt/scabbard/rings/bow-case lip. '
    'Original worn maps/leather/cloth/team assignments retained; no shader or geometry creation. Saved/reopened125 meshes,146 object '
    'states,3 rest rigs/poses,24 actions,269 material graphs and97 packed images exact within material-set binding changes. '
    'All36 native palette/opposite/pixel-density frames and composed comparisons reviewed; independent static palette review passed. '
    'Detailed private bow render-only under original hashes, never saved/distributed; global-tag cleanup failure after all36 PNGs preserved, '
    'completed PNGs hash/decode verified and corrected scoped cleanup tested separately with exact loaded preservation; render_recovery_receipt.json. Native '+scene['scene_sha256']+'. '
    'Private verified Downloads native ZIP and local Color_Review gallery. Receipt art/mameluke/design_r94/review_receipt.json. '
    'Color/trim author approval, motion carrier/all-action fit, other team/horse/loadout/gallery/bow-bank/export/runtime/game remain OPEN. '
    'Original action bank preserved, not connected/revalidated on static carrier. No shared Cataphract change, install, game/Steam/desktop.')
for path in [ART/'DESIGN.md',ART/'TRACKER.md',ART/'CODEX_HANDOFF_2026-10-07.md',SHARED/'WORK_LOG.md']:
    assert line not in path.read_text(encoding='utf-8')
    with path.open('a',encoding='utf-8') as stream:
        stream.write('\n'+line+'\n')
board=SHARED/'PROJECT_WORK_ITEMS.json'
raw=board.read_bytes().decode('utf-8')
before=json.loads(raw)
parent=next(row for row in before['deliverables'] if row['id']=='X-MAMELUKE')
item=next(row for row in parent['items'] if row['id']=='X-MAMELUKE-01')
start=raw.index('"id": "X-MAMELUKE-01"')
pos=raw.index('"evidence": ',start)+len('"evidence": ')
old,length=json.JSONDecoder().raw_decode(raw[pos:])
assert old==item['evidence'] and line not in old
new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+length:]
expected=copy.deepcopy(before)
next(row for row in next(row for row in expected['deliverables'] if row['id']=='X-MAMELUKE')['items']
     if row['id']=='X-MAMELUKE-01')['evidence']+=' '+line
assert json.loads(new)==expected and board.read_bytes().decode('utf-8')==raw
board.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:
    result=subprocess.run([sys.executable,'-X','utf8',str(SHARED/'tools/project_work_items.py')]+args,
                          cwd=SHARED,check=True,capture_output=True,text=True,encoding='utf-8')
    print(result.stdout.strip()[-1500:])
print('R94 native palette review, local gallery and verified private backup complete; author colors pending.')
