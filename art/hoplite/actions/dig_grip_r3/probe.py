"""Read actual R2 palm stations, arm joints and visible outfit selection."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2);ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());cfg['blocks']['dig_private']={'source':'dig_back_fix_r2/dig.json','action':'SharedHuman_Dig_R2_Phases','extras':'dig'}
poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses)
rows=[]
for phase,pose in poses.items():
 b1.apply_pose(ctx,pose);extra(phase);inv=extra.shovel.matrix_world.inverted();row={'phase':phase,'arms':{}}
 for s in 'lr':
  palm=ctx.rig.matrix_world@ctx.rig.pose.bones['hand_'+s].matrix@b2.palm_socket(s)
  row['arms'][s]={'palm_shovel':list(inv@palm.translation),'relative_rotation':[list(r) for r in inv.to_3x3()@palm.to_3x3()],'joints':{n:list(ctx.rig.matrix_world@ctx.rig.pose.bones[n+'_'+s].head) for n in ('upperarm','lowerarm','hand')},'wrist_deg':b2.wrist_bend(ctx,s)}
 rows.append(row)
report={'source':meta,'rig_world':[list(r) for r in ctx.rig.matrix_world],'shovel_world':[list(r) for r in extra.shovel.matrix_world],'shovel':full['shovel'],'rows':rows,'skinned':[{ 'name':o.name,'vertices':len(o.data.vertices),'groups':[g.name for g in o.vertex_groups]} for o in ctx.skinned]}
(HERE/'probe.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'shovel':report['shovel'],'sample':rows[0],'objects':[(o.name,len(o.data.vertices)) for o in ctx.skinned]},indent=2));extra.restore()
