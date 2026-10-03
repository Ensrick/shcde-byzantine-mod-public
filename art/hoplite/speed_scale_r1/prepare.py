"""Freeze the installed movement owner and enlarge only non-ladder sprite metadata."""
from pathlib import Path
import csv, hashlib, json, shutil
from decimal import Decimal

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def inv(p): return {f.relative_to(p).as_posix(): sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def save(p, d): p.write_text(json.dumps(d, indent=2)+'\n')

receipt = json.loads((ROOT/'runtime/hoplite-balance/installed.json').read_text())
assert sha(Path(receipt['dll'])) == receipt['dllSha256'].upper()
snapshot = HERE/'out/snapshot'
snapshot.mkdir(parents=True, exist_ok=False)
for item in receipt['sourceInputs']:
    source = Path(item['path'])
    assert sha(source) == item['sha256'].upper(), f'Installed source drift: {source}'
    target = snapshot/source.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
shutil.copytree(ROOT/'runtime/hoplite-balance/checks', snapshot/'runtime/hoplite-balance/checks',
                ignore=shutil.ignore_patterns('bin', 'obj'))
save(HERE/'baseline.json', {'movement': receipt, 'installed_preview_dll_sha256': sha(GAME/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')})

source = ROOT/'runtime/preview/out/units/Hoplite'
game_source = GAME/'BepInEx/plugins/ByzantinePreview/units/Hoplite'
before = inv(source)
assert before == inv(game_source), 'Installed Hoplite and repository mirror differ'
staged = HERE/'out/staged/units/Hoplite'
shutil.copytree(source, staged)
changes, tracks = [], []
for table in sorted(staged.rglob('frames.tsv')):
    track = table.parent
    if track.name == 'body_pikeman_ladder': continue
    original = table.read_text()
    lines = original.splitlines()
    assert lines[0].split('\t')[-1] == 'ppu'
    new_lines = [lines[0]]
    count = 0
    for line in lines[1:]:
        if not line: continue
        fields = line.split('\t')
        assert len(fields) == 10
        old = Decimal(fields[9])
        fields[9] = format(old/Decimal('1.1'), '.10g')
        assert abs(float(old/Decimal(fields[9])) - 1.1) < 1e-8
        new_lines.append('\t'.join(fields)); count += 1
    table.write_text('\n'.join(new_lines)+'\n')
    manifest = track/'manifest.json'
    doc = json.loads(manifest.read_text())
    doc['framesSha256'] = sha(table)
    previous = doc.get('spriteScale', 1)
    doc['spriteScale'] = float(Decimal(str(previous))*Decimal('1.1'))
    doc['displayScaleChange'] = {'multiplier': 1.1, 'previousSpriteScale': previous,
        'method': 'pixels-per-unit only; original pixels, rectangles and normalized pivots retained'}
    save(manifest, doc)
    changes += [p.relative_to(staged).as_posix() for p in (table, manifest)]
    tracks.append({'track': track.relative_to(staged).as_posix(), 'frames': count})
assert len(tracks) == 105
protected = [p for p in before if p not in changes and p != 'assets.sha256']
assert all(sha(staged/p) == before[p] for p in protected)
assert len([p for p in protected if '/body_pikeman_ladder/' in '/'+p]) == 60
after = inv(staged); after.pop('assets.sha256')
(staged/'assets.sha256').write_text(''.join(h.lower()+'\t'+p.replace('/', '\\')+'\n' for p,h in sorted(after.items())))
changes.append('assets.sha256')
save(HERE/'art_receipt.json', {'schema': 'hoplite_speed_scale_art/1', 'before': before,
    'after': inv(staged), 'changed': changes, 'tracks': tracks, 'displayMultiplier': 1.1,
    'ladderMultiplier': 1.0, 'ladderFilesUnchanged': 60, 'protectedFilesUnchanged': len(protected),
    'pngPixelsChanged': False, 'pivotsChanged': False, 'spriteRectanglesChanged': False})
print('Prepared105 non-ladder tracks; all60 ladder files and all image pixels unchanged')
