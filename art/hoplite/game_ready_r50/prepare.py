"""Claim Hoplite-only delivery and freeze approved inputs plus actual installation."""
import hashlib,json,subprocess,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];OUT=Path('D:/CodexArtReviews/hoplite_game_ready_r50');OUT.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
claim='2026-10-10 Sol Hoplite R50 CLAIM: Author requests install new approved digging/filling, all approved shields and model changes, Hoplite only. Own art/hoplite/game_ready_r50 and scoped installed ByzantinePreview Hoplite assets/runtime dig methods; never modify Vanguard/Sentinel or their sources. Preserve other runtime behavior, current sounds, movement speed/scale and shadow-free ladder. External render/build workspace D:/CodexArtReviews/hoplite_game_ready_r50. Install from committed inputs under shared lock with rollback and whole-install ABI.'
if claim.encode() not in (ROOT/'WORK_LOG.md').read_bytes():
 with (ROOT/'WORK_LOG.md').open('ab') as f:f.write(b'\n'+claim.encode()+b'\n')
hop=ROOT/'art/hoplite';approval=hop/'review/back_shield_r49/approval_20261010/AUTHOR_APPROVAL.json';a=json.loads(approval.read_bytes());scene=ROOT/a['scene']['path'];assert sha(scene)==a['scene']['sha256']
gold=json.loads((hop/'shield_icon_candidate/bright_gold_r6/manifest.json').read_bytes());patterns={}
for name in ('chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star'):
 source=Path(gold[name]['candidate']) if name in gold else hop/'shield_icon_candidate/smooth_face_r5'/name/f'hoplite_{name}.blend'
 assert source.is_file();patterns[name]={'scene':source.relative_to(ROOT).as_posix(),'sha256':sha(source)}
game=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition');plugin=game/'BepInEx/plugins/ByzantinePreview';baseline=OUT/'baseline';baseline.mkdir(exist_ok=True)
def freeze(source,dest):
 if dest.exists():assert sha(source)==sha(dest),('Baseline advanced',str(source))
 else:dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
for name in ('ByzantinePreview.dll','info.json'):freeze(plugin/name,baseline/name)
for name in ('appearances.txt','assets.sha256'):freeze(plugin/'units/Hoplite'/name,baseline/name)
for p in (plugin/'units/Hoplite').glob('variants/chi_rho_clean/*/manifest.json'):freeze(p,baseline/'tracks'/p.parent.name/p.name)
inventory={p.relative_to(game).as_posix():sha(p) for folder in ('BepInEx/plugins','BepInEx/config') for p in (game/folder).rglob('*') if p.is_file()}
native=game/'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll';inventory[native.relative_to(game).as_posix()]=sha(native)
data={'schema':'hoplite_r50_delivery/1','author_request':'Ok, get the new digging animation wired up and in-game so I can test digging and filling. Hoplite only, leave Vanguard and Sentinel to their agents. Get the shields, get all the new changes in the game','game':str(game),'external_out':str(OUT),'approval':{'path':approval.relative_to(ROOT).as_posix(),'sha256':sha(approval)},'approved_dig_scene':a['scene'],'patterns':patterns,'beards':['clean','black'],'plain_spawns':False,'display_scale':.99,'ladder_scale':.9,'dense_dig_phases':60,'native_work_updates':60,'native_work_delay':3,'source_motion_duration_s':3.2,'native_work_duration_s':1.5,'scope':'Hoplite art and exact-identity visual dig/fill selection only; no native state/timer/damage/speed/sound changes; other units preserved.','installed':False}
write(H/'inputs.json',data);write(OUT/'baseline.json',{'game':str(game),'plugin_dll_sha256':sha(baseline/'ByzantinePreview.dll'),'info':json.loads((baseline/'info.json').read_bytes()),'installed_inventory':inventory,'native_sha256':sha(native)});print('R50 frozen approved dig, six paints, both beards; baseline files',len(inventory),flush=True)
