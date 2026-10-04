"""Read-only installed-source diagnosis, no scene or game writes."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')]
sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2)
ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text())
poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses)
rows=[]
for phase,pose in poses.items():
 b1.apply_pose(ctx,pose);extra(phase);mw=ctx.rig.matrix_world
 row={'phase':phase,'legs':{}}
 for s in 'lr':
  hip,knee,ankle=[mw@ctx.rig.pose.bones[n+'_'+s].head for n in ('thigh','calf','foot')]
  axis=(ankle-hip).normalized();offset=knee-hip-axis*(knee-hip).dot(axis)
  row['legs'][s]={'hip':list(hip),'knee':list(knee),'ankle':list(ankle),'bend_forward_m':offset.dot(b2.FRONT),'bend_angle_deg':180-math.degrees((hip-knee).angle(ankle-knee)),'sole_min_mm':b1.sole_min(ctx,s)*1000}
 chest=mw@ctx.rig.pose.bones['spine_03'].matrix
 row['shield_chest_local']=[list(r) for r in chest.inverted()@ctx.props[b2.SHIELD].matrix_world]
 rows.append(row)
extra.restore();out={'source':meta,'appearance':bpy.data.filepath,'appearance_sha256':hashlib.file_digest(open(bpy.data.filepath,'rb'),'sha256').hexdigest(),'rows':rows}
(HERE/'baseline_probe.json').write_text(json.dumps(out,indent=2))
print('DIG_PROBE',json.dumps([{'phase':r['phase'],'left_forward_mm':round(r['legs']['l']['bend_forward_m']*1000,2),'right_forward_mm':round(r['legs']['r']['bend_forward_m']*1000,2),'left_bend_deg':round(r['legs']['l']['bend_angle_deg'],2)} for r in rows]),flush=True)
