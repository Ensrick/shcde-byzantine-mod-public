"""Actual distal arm triangles vs cuirass, and shield vs actual body/tool."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2);ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());rows=[];selections={}
def tree(obj,side=None):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();verts=[obj.matrix_world@v.co for v in me.vertices]
 if side:
  names={g.index:g.name for g in obj.vertex_groups};allowed={f'lowerarm_{side}',f'hand_{side}',*[n for n in names.values() if n.endswith('_'+side) and n.split('_')[0] in ('thumb','index','middle','ring','pinky')]}
  good=[sum(g.weight for g in v.groups if names[g.group] in allowed)>.70 for v in me.vertices];polys=[tuple(p.vertices) for p in me.polygons if all(good[i] for i in p.vertices)]
  selections.setdefault(side,{})[obj.name]=len(polys)
 else:polys=[tuple(p.vertices) for p in me.polygons]
 ev.to_mesh_clear();assert polys;return BVHTree.FromPolygons(verts,polys)
for variant in ('before','candidate'):
 cfg['blocks']['dig_private']={'source':'dig_back_fix_r2/dig.json' if variant=='before' else 'dig_grip_r3/dig.json','action':'SharedHuman_Dig_R2_Phases' if variant=='before' else 'SharedHuman_Dig_R3_Phases','extras':'dig'}
 poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses)
 for phase,pose in poses.items():
  for n,values in full.get('left_digit_pose_wxyz_per_phase',{}).items():ctx.finger_pose[n]=Quaternion(values[phase-1])
  b1.apply_pose(ctx,pose);extra(phase);torso=tree(bpy.data.objects['Byzantine_Quilted_Cuirass']);row={'variant':variant,'phase':phase,'distal_arm_torso_pairs':{}}
  for side in 'lr':
   row['distal_arm_torso_pairs'][side]=sum(len(tree(bpy.data.objects[n],side).overlap(torso)) for n in ('Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()))
   assert sum(selections[side].values())>20
  shield=ctx.props[b2.SHIELD];objects=[o for o in ctx.skinned if o.name not in b2.INSIDE_HEAD]+[ctx.props[b1.HELMET],extra.shovel]
  row['shield_contacts']={o.name:b2.overlap_count(shield,o) for o in objects};rows.append(row)
 extra.restore()
 if variant=='before':
  for o in extra.made:bpy.data.objects.remove(o,do_unlink=True)
report={'status':'sampled actual triangle check; author review pending','selection_policy':'evaluated distal arms/hands fingers: all face vertices have >.70 lowerarm/hand/digit weight; propagated modifier weights, excludes upperarm shoulder seams','selected_faces':selections,'rows':rows,'limitations':['Triangle crossings miss fully contained surfaces.','No continuous collision claim; checks15native held phases.']}
(HERE/'contact_checks.json').write_text(json.dumps(report,indent=2)+'\n');print('ARM_CONTACTS',json.dumps({'selections':report['selected_faces'],'before_pairs':sum(sum(r['distal_arm_torso_pairs'].values()) for r in rows if r['variant']=='before'),'candidate_pairs':sum(sum(r['distal_arm_torso_pairs'].values()) for r in rows if r['variant']=='candidate'),'candidate_shield_pairs':sum(sum(r['shield_contacts'].values()) for r in rows if r['variant']=='candidate')}),flush=True)
