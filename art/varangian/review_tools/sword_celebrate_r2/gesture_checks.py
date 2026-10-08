"""Actual saved limb trajectories distinguish the previous single-arm salute."""
import bpy,json,hashlib,math
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
def measure(path,shake_frames):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
 sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
 for o in sc.objects:
  if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
 sc.frame_set(25);bpy.context.view_layer.update();start={s:rig.pose.bones['hand_'+s].head.z for s in ('l','r')}
 rows=[]
 for i in range(2*(shake_frames[1]-25)+1):
  t=25+i*.5;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
  row={'frame':t}
  for s in ('l','r'):
   a,b,c=[rig.pose.bones[n+'_'+s].head.copy() for n in ('upperarm','lowerarm','hand')]
   row[s]={'hand':list(c),'elbow':list(b),'hand_raise_m':c.z-start[s],'elbow_flex_deg':math.degrees((b-a).angle(c-b))}
  rows.append(row)
 peak={s:max(x[s]['hand_raise_m'] for x in rows) for s in ('l','r')}
 hold=[x for x in rows if shake_frames[0]<=x['frame']<=shake_frames[1]]
 span={s:{'hand_z_m':max(x[s]['hand'][2] for x in hold)-min(x[s]['hand'][2] for x in hold),'elbow_flex_deg':max(x[s]['elbow_flex_deg'] for x in hold)-min(x[s]['elbow_flex_deg'] for x in hold)} for s in ('l','r')}
 passed=all(peak[s]>.20 and span[s]['hand_z_m']>.045 and span[s]['elbow_flex_deg']>15 for s in ('l','r'))
 return {'candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'sample_count':len(rows),'peak_hand_raise_m':peak,'shake_motion_span':span,'passed':passed,'rows':rows,'limitations':['Action-specific hand-rise and elbow/hand shake amplitudes; no universal brachiation, dynamics or anatomy certification.']}
baseline=ROOT/'art/varangian/review/sword_celebrate_r1/Varangian_Sword_Celebration_R1_body.blend'
red=measure(baseline,(67,79));(OUT/'gesture_baseline_red.json').write_text(json.dumps(red,indent=2));assert not red['passed'],'Baseline must reproduce missing dual-arm shakes'
r=json.loads((OUT/'manifest.json').read_text());p=OUT/r['candidate']
green=measure(p,(57,105));(OUT/'gesture_checks.json').write_text(json.dumps(green,indent=2))
print('GESTURE_CHECKS',green['peak_hand_raise_m'],green['shake_motion_span'],flush=True)
assert green['passed'],'Both arms must rise and actively flex through the shake'
