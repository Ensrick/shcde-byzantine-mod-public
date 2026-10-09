"""Freeze actual live installation and the twelve current approved animation inputs."""
import argparse,json,hashlib,shutil,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
receipt=read(R/'runtime/units/installed.json');G=Path(receipt['game']);P=G/'BepInEx/plugins/ByzantineUnits'
base=O/'baseline';base.mkdir();shutil.copytree(P/'units/Vanguard',base/'Vanguard')
for name in ['ByzantineUnits.dll','info.json']:shutil.copy2(P/name,base/name)
shutil.copy2(R/'runtime/units/installed.json',base/'installed.json');shutil.copy2(G/'BepInEx/LogOutput.log',base/'LogOutput.log')
source=Path(receipt['buildFolder']);assert source.is_dir()
shutil.copytree(source,O/'baseline_source',ignore=shutil.ignore_patterns('bin','obj','*.tar'))
inventory={p.relative_to(O/'baseline_source').as_posix():sha(p) for p in (O/'baseline_source').rglob('*') if p.is_file()}
(O/'source_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf-8')
oldplan=read(source.parents[1]/'plan.json');groups=oldplan['groups']+read(R/'art/vanguard/game_ready_r122/plan.json')['groups']
assert len(groups)==12
for group in groups:assert sha(group['scene'])==group['sha256'].lower()
scripts=['art/vanguard/game_ready_r122/render.py','art/vanguard/appearance_r125/material_adapter.py','art/vanguard/appearance_r126/adapter.py','art/vanguard/appearance_r127/adapter.py','art/vanguard/appearance_r132/pattern_adapter.py','art/vanguard/team_review_r134/materials.py','art/vanguard/spathion_r129/adapter.py','art/vanguard/spathion_r131/fit.py','art/hoplite/sprites/sprite_config.json','runtime/preview/tools/render_identity_sprites.py','art/hoplite/sprites/render_sprites.py','art/hoplite/sprites/finish_sprites.py']
plan={'output':str(O),'game':str(G),'plugin':str(P),'baseline_version':receipt['version'],'baseline_dll_sha256':sha(P/'ByzantineUnits.dll'),'baseline_atlas_sha256':sha(P/'units/Vanguard/body_skirmisher/manifest.json'),'groups':groups,'patterns':read(R/'art/vanguard/appearance_r127/artwork_manifest.json'),'script_hashes':{p:sha(R/p) for p in scripts},'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'scope':'Current twelve approved idle/movement/melee/Cheer banks,9 shield patterns, darker team materials, spathion. Legacy blocked dig/other banks preserved.'}
(O/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8');print('R135 frozen12 groups,9 patterns',flush=True)
