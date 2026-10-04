"""Use the lit anatomical profile to make the guard's air gap readable."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H/'manifest.json').read_text());p=Path(m['candidate']);assert sha(p)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
F=Matrix(json.loads((H/'probe.json').read_text())['head_frame']);old=bpy.data.objects[m['old_helmet']];new=bpy.data.objects[m['active_helmet']]
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');cam=gk.ensure_camera('R13_Lit_True_Profile');receipt=json.loads((H/'review/media_receipt.json').read_text())
for state in ('before','after'):
 old.hide_render=state!='before';new.hide_render=state!='after';gk.aim_camera(cam,Vector((.01,-.33,2.25)),F.col[0].xyz.normalized(),.69)
 p=H/'review'/f'{state}_true_side.png';gk.render_png(cam,p,(650,700))
 row=next(r for r in receipt['views'] if r['state']==state and r['view']=='true_side');row['sha256']=sha(p);print('## lit profile',state,flush=True)
(H/'review/media_receipt.json').write_text(json.dumps(receipt,indent=2))
