"""Freeze existing approved action poses for the shield/sleeve appearance export."""
import json,hashlib,os
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];HOP=H.parent
def read(p):return json.loads(p.read_bytes())
cfg=read(HOP/'game_ready_r1/sprite_config.json');del cfg['blocks']['dig'];del cfg['blocks']['dig_private']
for name,spec in read(HOP/'deaths_game_ready_r1/sprite_config.json')['blocks'].items():
 if name.startswith('death_'):cfg['blocks'][name]=spec
cfg['blocks']['ladder_private']=read(HOP/'game_ready_ladder_r3/sprite_config.json')['blocks']['ladder_private']
for name,spec in read(HOP/'combat_game_ready_r6/sprite_config.json')['blocks'].items():
 if name.startswith('attack_'):cfg['blocks'][name]=spec
for name,spec in read(HOP/'attacks_game_ready_r2/sprite_config.json')['blocks'].items():
 if name.startswith('attack_'):cfg['blocks']['building_'+name]=spec
cfg['team_colour']['regions'][0]['expected_faces']=576
cfg['render']['device']='GPU';cfg['notes']+=['R50 appearance-only export: approved R6 smooth/brighter shields and sleeve join; action poses retained. Legacy main dig slots are sourced from the separate approved native dig export.']
(H/'sprite_config.json').write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf-8')
inputs=read(H/'inputs.json');paths={HOP/'game_ready_r1/render.py',HOP/'sleeve_join_r1/apply_sleeve_join.py',HOP/'game_ready_ladder_r3/render.py',HOP/'sprites/render_sprites.py',HOP/'sprites/finish_sprites.py',ROOT/'runtime/preview/tools/build_preview_assets.py'}
for spec in cfg['blocks'].values():paths.add(HOP/'actions'/spec['source'])
for folder in ('actions','gear'):
 paths.update((HOP/folder).glob('*.py'))
paths.update((HOP/'sprites').glob('*.py'));paths.add(HOP/'sleeve_join_r1/sleeve_colour_r2.py')
paths.update((HOP/'shield_icon_candidate/round2').glob('*.py'));paths.update((HOP/'shield_icon_candidate/patterns_round4').glob('*.py'))
paths.add(HOP/'sprites/candidates/sleeve_match/sprite_config.candidate.json')
paths.update(ROOT/v['scene'] for v in inputs['patterns'].values())
paths.update((ROOT/v['scene']).parent/'sprite_config.candidate.json' for v in inputs['patterns'].values())
inputs['inputs']={Path(os.path.abspath(p)).relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths) if p.exists()};(H/'inputs.json').write_text(json.dumps(inputs,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('Frozen action blocks',len(cfg['blocks']),'source/recipe files',len(inputs['inputs']))
