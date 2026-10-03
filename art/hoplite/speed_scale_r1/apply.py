"""Change only the installed movement owner's two sources and project version."""
from pathlib import Path
import hashlib, json, shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SNAP=HERE/'out/snapshot'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
baseline=json.loads((HERE/'baseline.json').read_text())
changed={'runtime/hoplite-balance/src/HopliteMovementRuntime.cs',
         'runtime/hoplite-balance/src/HopliteBalancePlugin.cs',
         'runtime/hoplite-balance/ByzantineHopliteBalance.csproj'}
for name in changed:
    shutil.copy2(ROOT/name,SNAP/name)
    patch=HERE/'runtime_patch'/name;patch.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(SNAP/name,patch)
for p in (ROOT/'runtime/hoplite-balance/checks').glob('*'):
    if p.suffix in ('.cs','.csproj'):
        shutil.copy2(p,SNAP/'runtime/hoplite-balance/checks'/p.name)
        patch=HERE/'checks_patch'/p.name;patch.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,patch)
protected={}
for item in baseline['movement']['sourceInputs']:
    relative=Path(item['path']).relative_to(ROOT).as_posix()
    if relative not in changed:
        assert sha(SNAP/relative)==item['sha256'].upper(),relative
        protected[relative]=sha(SNAP/relative)
reference=Path(baseline['preview_snapshot']) if 'preview_snapshot' in baseline else ROOT/'art/hoplite/combat_game_ready_r6/out/runtime_snapshot'
if 'preview_sources' in baseline:
    preview_sources=baseline['preview_sources']
else:
    preview_sources=json.loads((ROOT/'art/hoplite/combat_game_ready_r6/runtime_source_proof.json').read_text())['candidate_sources']
for name,hash_ in preview_sources.items():
    p=reference/'runtime/preview/src'/name;assert sha(p)==hash_
    target=SNAP/'runtime/preview/src'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
for p in (reference/'runtime/preview/checks').glob('*'):
    if p.suffix in ('.cs','.csproj'):
        target=SNAP/'runtime/preview/checks'/p.name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
shutil.copy2(reference/'runtime/preview/info.json',SNAP/'runtime/preview/info.json')
installed=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')
assert sha(installed)==baseline['installed_preview_dll_sha256']
dll=SNAP/'runtime/preview/bin/Release/net481/ByzantinePreview.dll'
dll.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(installed,dll)
(HERE/'source_proof.json').write_text(json.dumps({'protected_sources':protected,
    'candidate_sources':{name:sha(SNAP/name) for name in changed},
    'preview_source_dll_sha256':baseline['installed_preview_dll_sha256'],
    'preview_dll_changed':False},indent=2)+'\n')
print('Frozen installed movement owner; five unrelated source inputs retained; Preview DLL unchanged')
