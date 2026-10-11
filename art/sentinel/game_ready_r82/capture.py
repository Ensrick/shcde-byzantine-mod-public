"""Freeze approved dig inputs and exact installed cosmetic baseline."""
import json,hashlib,shutil,subprocess,argparse
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
out=a.out.resolve();out.mkdir(exist_ok=False);game=a.game.resolve();plugin=game/'BepInEx/plugins/ByzantineUnits';atlas=plugin/'units/Sentinel/body_archer'
current=json.loads((ROOT/'art/sentinel/DIG_CURRENT.json').read_text());scene=ROOT/current['candidate']['path'];assert sha(scene)==current['candidate']['sha256']
patterns=json.loads((ROOT/'art/sentinel/review/team_palette_r64/APPROVED_PATTERNS.json').read_text())['patterns']
for item in patterns:
 path=ROOT/'art/sentinel'/item['candidate'];assert sha(path)==item['candidate_sha256']
 item['resolved_input']=str(path)
inventory={p.relative_to(game).as_posix():sha(p) for folder in ('BepInEx/plugins','BepInEx/config') for p in (game/folder).rglob('*') if p.is_file()}
for name in ('ByzantineUnits.dll','info.json'):shutil.copy2(plugin/name,out/name)
for name in ('manifest.json','frames.tsv','coverage.json','sentinel_r80.json','page25.png','page25_m.png','page26.png','page26_m.png'):shutil.copy2(atlas/name,out/name)
logs=out/'logs';logs.mkdir()
for name in ('BepInEx/LogOutput.log','BepInEx/byzantine-install-journal.jsonl'):
 path=game/name
 if path.exists():shutil.copy2(path,logs/path.name)
base={'game':str(game),'approved_scene':current['candidate'],'patterns':patterns,'installed_inventory':inventory,'atlas_sha256':sha(atlas/'manifest.json'),'frames_sha256':sha(atlas/'frames.tsv'),'dll_sha256':sha(plugin/'ByzantineUnits.dll'),'source_commit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),'author_words':"Looks good, let's get the corrected digging animation in-game.",'approval_date':'2026-10-10','native_cycle_updates':64,'native_cycle_seconds':1.6,'pose_count':64,'dig_first':29952,'pattern_stride':2048,'facings':8,'fill':'reverse same dense bank','installed':False}
(out/'baseline.json').write_text(json.dumps(base,indent=2)+'\n');print('R82_CAPTURE_PASS',len(inventory),'protected inputs')
