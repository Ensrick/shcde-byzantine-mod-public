"""Read-only surface/socket diagnosis of rejected floating shield."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2);ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());cfg['blocks']['dig_private']={'source':'dig_back_fix_r1/dig.json','action':'SharedHuman_Dig_R1_Phases','extras':'dig'}
poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses);b1.apply_pose(ctx,poses[8]);extra(8)
report={'source':meta,'meshes':[],'bones':{},'shield_local_bbox':{},'body_back_coordinates':[]}
for o in ctx.skinned:
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();pts=[o.matrix_world@v.co for v in me.vertices]
 report['meshes'].append({'name':o.name,'bounds':[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]});ev.to_mesh_clear()
for n in ('pelvis','spine_01','spine_02','spine_03','neck_01'):
 b=ctx.rig.pose.bones[n];report['bones'][n]={'head':list(ctx.rig.matrix_world@b.head),'tail':list(ctx.rig.matrix_world@b.tail),'world_matrix':[list(r) for r in ctx.rig.matrix_world@b.matrix]}
o=ctx.props[b2.SHIELD];report['shield_local_bbox']={i:[min(v.co[i] for v in o.data.vertices),max(v.co[i] for v in o.data.vertices)] for i in range(3)}
report['shield_world_matrix']=[list(r) for r in o.matrix_world]
(HERE/'inspection.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
