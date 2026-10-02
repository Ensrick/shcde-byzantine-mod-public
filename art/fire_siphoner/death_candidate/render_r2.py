"""Actual Cycles death proofs/clips. No saved scene or sprite export."""
import bpy,sys,json,math,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent;OUT=HERE/'r2'
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import b1_common as b1,anim_cookbook as ac,gear_kit as gk,fs_look,team_review_r22 as team
kind=next((s for s in sys.argv if s in ('arrow','forward')),'arrow');r=json.loads((OUT/f'{kind}_receipt.json').read_text(encoding='utf-8'));scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG]
ac.play(rig,bpy.data.actions[r['actions']['body']]);ac.play(bpy.data.objects[r['objects']['held']],bpy.data.actions[r['actions']['held']]);ac.play(bpy.data.objects[r['objects']['drop']],bpy.data.actions[r['actions']['drop']])
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=6;scene.cycles.use_denoising=True;team.apply('red')
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
bpy.ops.mesh.primitive_plane_add(size=12,location=(0,0,b1.GROUND_Z-.0005));floor=bpy.context.object;floor.name='FS review ground temporary';m=bpy.data.materials.new('FS temporary review ground');m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.13,.14,.15,1);p.inputs['Roughness'].default_value=.9;floor.data.materials.append(m)
cam=gk.three_quarter_camera(name='FS Death Review');proof='--proof' in sys.argv
views=[('three_quarter',(2.7,5,-1.4)),('side',(1,0,-.3)),('sprite',(0,math.cos(math.radians(30)),-math.sin(math.radians(30))))]
releaseproof='--release-proof' in sys.argv
if releaseproof:views=views[:2]
if proof:views.insert(0,('front',(0,1,-.3)))
frames=[1,r['release']-1,r['release']+10,60,90] if proof else list(range(1,91,3))+[90]
if releaseproof:frames=[r['release']-2,r['release'],r['release']+1,r['release']+3,r['release']+6,r['release']+10,r['release']+16,60,90]
for view,d in views:
 gk.aim_camera(cam,(0,.1,.72),d,3.7);folder=OUT/('release_proof' if releaseproof else ('proof' if proof else 'frames'))/kind/view;folder.mkdir(parents=True,exist_ok=True)
 for f in frames:
  scene.frame_set(f);gk.render_png(cam,folder/f'{f:03d}.png',(480,440) if view!='sprite' else (384,352));print('DEATH RENDER',kind,view,f,flush=True)
record={'loaded_review_scene_sha256':r['candidate_sha256'],'kind':kind,'frames':frames,'views':[v for v,d in views],'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'png_sha256':{str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for v,d in views for p in [OUT/('release_proof' if releaseproof else ('proof' if proof else 'frames'))/kind/v/f'{f:03d}.png' for f in frames]}}
(OUT/(kind+'_'+('release_render' if releaseproof else ('proof_render' if proof else 'clip_render'))+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
print('DEATH RENDER FINISHED',kind,flush=True)
