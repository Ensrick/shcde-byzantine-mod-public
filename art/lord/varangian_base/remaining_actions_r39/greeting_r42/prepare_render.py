"""Bind a real saved R42 actor to an explicit fresh key-pose or motion bank."""
import argparse,hashlib,json
from pathlib import Path
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x):
 with Path(p).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2);f.write('\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--actor',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--mode',choices=('key','motion'),required=True);p.add_argument('--scene',type=Path);p.add_argument('--cape-object')
 a=p.parse_args();r=read(a.actor);assert r['schema']=='lord_r42_unarmed_greeting_actor/1' and r['saved_reopen'] and r['full_static_preservation']
 assert sha(r['candidate']['path'])==r['candidate']['sha256'] and sha(r['hand_profile']['path'])==r['hand_profile']['sha256']
 assert r['clock']==dict(frame_start=0,frame_end=432,fps=60,fps_base=1)
 scene=a.scene or Path(r['candidate']['path']);assert scene.is_file() and bool(a.scene)==bool(a.cape_object)
 frames=[0,51,108,150,192,240,318,372,402,432] if a.mode=='key' else list(range(0,433,2))
 views={'front_quarter':[3,-4,.1],'rear_quarter':[-3,4,.1],'right_side':[-4,0,.1]}
 plan=dict(scene=str(scene.resolve()),scene_sha256=sha(scene),actor_receipt=str(a.actor.resolve()),actor_receipt_sha256=sha(a.actor),
  hand_profile=r['hand_profile']['path'],hand_profile_sha256=r['hand_profile']['sha256'],frames=frames,views=views,
  scope='Actual full unarmed greeting '+a.mode+' review; original model preserved; '+('fresh solved cloak' if a.scene else 'cape intentionally absent for body diagnostics')+'; no author acceptance or game export claimed.',
  cape_object=a.cape_object)
 plan_path=a.out.with_name(a.out.name+'_PLAN.json');deps_path=a.out.with_name(a.out.name+'_DEPENDENCIES.json')
 assert not a.out.exists() and not plan_path.exists() and not deps_path.exists()
 deps=dict(r['authorities'])
 deps.update({str(Path(p).resolve()):sha(p) for p in [a.actor,OWN/'render.py',OWN/'prepare_render.py',
  OWN.parent/'media/pixel_guard.py',OWN.parent/'signature_memory/rest_eevee_motion_v1/render_eevee.py',
  REPO/'art/hoplite/sprites/render_sprites.py',REPO/'art/hoplite/sprites/sprite_config.json']})
 assert all(sha(k)==v for k,v in deps.items())
 write(plan_path,plan);deps[str(plan_path.resolve())]=sha(plan_path);write(deps_path,deps)
 print(json.dumps(dict(scene=str(scene),scene_sha256=plan['scene_sha256'],output=str(a.out),plan=str(plan_path),dependencies=str(deps_path))))
if __name__=='__main__':main()
