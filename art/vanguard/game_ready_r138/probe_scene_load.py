"""Bounded native load experiment; no GPU, edits, saves or game writes."""
import json,sys,hashlib,re
from pathlib import Path
import bpy
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(H),str(H.parent/'game_ready_r135')]
import resources,scene_loader
out=Path(sys.argv[sys.argv.index('--')+1]);resources.require(out.parent,minimum_commit=8*2**30,minimum_disk=2**30)
p=json.loads(Path('C:/CodexArtWork/vanguard-game-r135/plan.json').read_text());g=next(x for x in p['groups'] if x['name']=='passing_cut');source=Path(g['scene'])
assert hashlib.sha256(source.read_bytes()).hexdigest()==g['sha256']
log=Path(p['output'])/'logs/passing_cut_chevrons_white_render_single.log'
with log.open(encoding='utf-8',errors='replace') as stream:
 native_name=next(re.search(r'\| ([^|]+), ViewLayer \|',line).group(1) for line in stream if re.search(r'\| ([^|]+), ViewLayer \|',line))
scene=scene_loader.load(source,g['action'],native_name);action=bpy.data.actions[g['action']]
rigs=[o for o in scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action==action]
assert len(rigs)==1
record={'scene':g,'nativeSceneName':native_name,'originalRenderLogSHA256':hashlib.sha256(log.read_bytes()).hexdigest(),'objectCount':len(scene.objects),'actionCount':len(bpy.data.actions),'meshCount':len(bpy.data.meshes),'visibleMeshCount':sum(o.type=='MESH' and not o.hide_render for o in scene.objects),'boneCount':len(rigs[0].pose.bones),'resources':resources.snapshot(out.parent),'loaderSHA256':hashlib.sha256((H/'scene_loader.py').read_bytes()).hexdigest(),'scope':'Actual source scene load only; pixel/pose equivalence not established; no source save/render/game.'}
assert record['visibleMeshCount']>10
out.write_text(json.dumps(record,indent=2)+'\n');print('Actual scene-only native load',record,flush=True)
