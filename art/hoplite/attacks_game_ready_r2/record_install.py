"""Record a completed install while preserving unrelated working-tree and staged edits."""
from pathlib import Path
import hashlib, json, os, subprocess

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent

def git(*args, env=None, data=None):
    p = subprocess.run(['git', *args], cwd=ROOT, env=env, input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout.decode('utf-8')

receipt = json.loads((HERE / 'installation.json').read_text(encoding='utf-8-sig'))
installed = json.loads((ROOT / 'runtime/preview/installed.json').read_text(encoding='utf-8-sig'))
export = json.loads((HERE / 'receipt.json').read_text())
assert installed['hopliteThreeAttacksR2']['at'] == receipt['at']
game = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/BepInEx/plugins/ByzantinePreview')
for row in installed['files']:
    p = game / row['path'].replace('\\', '/')
    assert p.stat().st_size == row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest().upper() == row['sha256'].upper(), p

note = f'''### Hoplite three single attacks installed — 2026-10-02

Author approved all three R2 stabs and requested smooth, fast native-window
playback. Installed source `{receipt['runtimeCommit'][:8]}` retains the four
native melee passes as low / high / low / overhand: 21 / 45 / 21 / 45 updates
(0.525 / 1.125 seconds at normal speed). The 32 sampled sprite poses reach full
extension at native hit counter 3 and recover to guard within the same window;
speed and pause follow the engine clock. Damage and sound banks are unchanged.

All seven shields and both beard appearances passed crop round-trip, decoded
PNG/mask, slot, pivot and inventory checks: 32,256 unique frames. The 288 exported
geometry samples passed the scoped wrist and clearance checks. The twelve native
style/aim transitions share the same exported guard pose. Complete runtime
checks and the actual installer against workspace copies passed, including an
injected post-write failure that restored original art, runtime and receipt.
The game was closed during installation and was not launched by this task;
live combat QA remains unverified.

Receipt: `art/hoplite/attacks_game_ready_r2/installation.json`. Runtime startup
marker: `Hoplite attacks ready: three single-strike styles`; first-use markers
name each style. Existing movement, shadow-free climbing, deaths, audio,
configuration and all unrelated installed files were retained. For rollback,
close the game and use `art/hoplite/attacks_game_ready_r2/rollback.ps1`; it checks
for later installation drift before restoring backup `{receipt['backup']}`.
'''
owned = ['art/hoplite/attacks_game_ready_r2', 'art/hoplite/APPROVALS.md',
         'runtime/preview/installed.json']
# Generated runtime/out art is intentionally ignored, as in prior installs.
# The checked export receipt records all before/after hashes of these local files.
staged = git('diff', '--cached', '--name-only').splitlines()
source_head = git('rev-parse', 'HEAD').strip()
assert not any(any(p == own or p.startswith(own + '/') for own in owned) for p in staged), staged
old_design_index = git('show', ':DESIGN.md')
design_head = git('show', 'HEAD:DESIGN.md')
heading = '### Hoplite three single attacks installed'
for p in [ROOT / 'DESIGN.md', ROOT / 'art/hoplite/APPROVALS.md']:
    text = p.read_text(encoding='utf-8')
    if heading not in text:
        p.write_text(text + '\n\n' + note, encoding='utf-8')
assert heading not in design_head, 'Install already recorded'
env = os.environ.copy()
env['GIT_INDEX_FILE'] = str(HERE / 'out/install.index')
git('read-tree', 'HEAD', env=env)
git('add', '--', *owned, env=env)
blob = git('hash-object', '-w', '--stdin', data=(design_head + '\n\n' + note).encode()).strip()
git('update-index', '--cacheinfo', '100644', blob, 'DESIGN.md', env=env)
assert git('rev-parse', 'HEAD').strip() == source_head, 'Concurrent commit; preserve index and retry'
print(git('commit', '-m', 'Hoplite: install three verified native-window attacks', env=env))
git('reset', '--', *owned)
if 'DESIGN.md' in staged:
    # Carry the committed note into the original staged version, retaining its edits.
    blob = git('hash-object', '-w', '--stdin', data=(old_design_index + '\n\n' + note).encode()).strip()
    git('update-index', '--cacheinfo', '100644', blob, 'DESIGN.md')
else:
    git('reset', '--', 'DESIGN.md')
assert git('diff', '--cached', '--name-only').splitlines() == staged, 'Foreign staging changed'
print('Installed inventory verified; foreign staging preserved:', len(staged))
