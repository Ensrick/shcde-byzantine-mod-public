"""Snapshot the exact installed spear-audio R3 runtime; keep other chats' sources outside the build."""
from pathlib import Path
import json,hashlib,shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
BASE=ROOT/'runtime/preview/out/spear_audio_r3/runtime_snapshot'
SNAP=HERE/'out/runtime_snapshot';PATCH=HERE/'runtime_patch';PATCH.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
proof=json.loads((ROOT/'runtime/preview/out/spear_audio_r3/validation.json').read_text())
game=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
installed=game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll'
assert sha(installed)==proof['candidateDllSha256'],'Installed runtime drift; recover new baseline before building'
changed={'HopliteAppearanceArt.cs','SpriteSwap.cs','PreviewPlugin.cs','SpearImpactAudioRuntime.cs'}
sources={}
for name,hash_ in proof['candidateSources'].items():
 p=BASE/'runtime/preview/src'/name;assert sha(p)==hash_,name
 dest=SNAP/'runtime/preview/src'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
 sources[name]=hash_
 if name in changed and not (PATCH/name).exists():shutil.copy2(p,PATCH/name)
for path in ['runtime/preview/ByzantinePreview.csproj','runtime/preview/info.json','runtime/shared/HorseCoatState.cs']:
 dest=SNAP/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/path,dest)
for p in (BASE/'runtime/preview/checks').glob('*'):
 if p.suffix in ('.cs','.csproj'):
  dest=SNAP/'runtime/preview/checks'/p.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
(HERE/'runtime_baseline.json').write_text(json.dumps({'baseline_dll_sha256':sha(installed),'baseline_source_receipt_sha256':sha(ROOT/'runtime/preview/out/spear_audio_r3/validation.json'),'sources':sources,'changed_existing_sources':sorted(changed),'installed_game':str(game),'source_snapshot':str(BASE)},indent=2)+'\n')
print('Verified installed baseline; frozen',len(sources),'source files; scoped patch templates ready')
