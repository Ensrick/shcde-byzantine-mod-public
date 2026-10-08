"""Capture actual Hoplite celebration via its renderer; no source edits."""
import bpy, hashlib, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/hoplite/actions'),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')]
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2)
path=REPO/'art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(path));ctx=b1.Ctx();ctx.detach();b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text(encoding='utf-8'))
poses,meta,full=rs.load_block(cfg,'celebrate')
assert meta['action']=='Hoplite_B3_Celebrate_Phases'
assert meta['sha256']=='be09ab938b149ecda8f163d60ebc72bd935a6ba58bda1d9bd1545f6b2145b32c'
assert len(poses)==8
out={'model':path.relative_to(REPO).as_posix(),'model_sha256':sha(path),'source':meta,'body_bones':b1.BODY,'finger_bones':sorted(b1.FINGERS),
 'rest':{n:[list(r) for r in ctx.rig.data.bones[n].matrix_local] for n in b1.BODY},'poses':{},
 'native_tables':[[1,2,3,4,3,2,1,2,3,4,3,2],[5,5,6,6,7,7,8,8,5,5,6,6,7,7,8,8]],'seconds_per_entry':.125}
for phase,pose in poses.items():
 b1.apply_pose(ctx,pose);bpy.context.view_layer.update()
 out['poses'][str(phase)]={n:{'q':list(ctx.rig.pose.bones[n].rotation_quaternion),'loc':list(ctx.rig.pose.bones[n].location),'scale':list(ctx.rig.pose.bones[n].scale),'matrix':[list(r) for r in ctx.rig.pose.bones[n].matrix]} for n in b1.BODY}
p=HERE/'source_capture.json';assert not p.exists();p.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('Actual B3 celebration captured:8 complete body poses,25 body bones; source unchanged.',flush=True)
