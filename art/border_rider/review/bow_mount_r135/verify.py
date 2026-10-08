"""Reopened physical saddle/case endpoints and complete whole/half gait checks."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world,tree
rec=json.loads((O/'fit_receipt.json').read_text());p=R/rec['candidate']
assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;start=sc.frame_start
case=bpy.data.objects['BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case'];tack=bpy.data.objects['BR_R89_Display_BR_Tack']
body=[bpy.data.objects[n] for n in ('BR_R89_Display_Warrior_Part_Leg_L_R44_Live','BR_R89_Display_Warrior_Part_Skirt_L_R44_Live','BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth')]
checks=[]
for i in range(49):
 f=start+i/2;sc.frame_set(int(f),subframe=f-int(f));tt=tree(tack);ct=tree(case);rows=[]
 for j in (1,2):
  ob=bpy.data.objects['R133_Extra_Saddle_Suspension_'+str(j)];a=world(ob);s=a[:4].mean(0);c=a[-4:].mean(0)
  gap_s=float(tt.find_nearest(s)[3]);gap_c=float(ct.find_nearest(c)[3]);ot=tree(ob);hits={b.name:len(ot.overlap(tree(b))) for b in body}
  rows.append({'strap':j,'saddle_endpoint_gap_m':gap_s,'case_endpoint_gap_m':gap_c,'rider_cape_contacts':hits})
 checks.append({'frame':f,'strap_checks':rows})
(O/'endpoint_diagnostics.json').write_text(json.dumps({'candidate_sha256':rec['candidate_sha256'],'checks':checks},indent=2)+'\n')
print('## endpoint max saddle',max(x['saddle_endpoint_gap_m'] for r in checks for x in r['strap_checks']),'case',max(x['case_endpoint_gap_m'] for r in checks for x in r['strap_checks']),flush=True)
assert max(x['saddle_endpoint_gap_m'] for r in checks for x in r['strap_checks'])<.0005
assert max(x['case_endpoint_gap_m'] for r in checks for x in r['strap_checks'])<.0005
assert all(v==0 for r in checks for x in r['strap_checks'] for v in x['rider_cape_contacts'].values()),'Strap crosses rider/cape'
probe=json.loads((O/'fit_probe.json').read_text());old_gap=probe['baseline']['max_min_gap_m'];new_gap=max(r['case_horse_min_gap_m'] for r in rec['checks'])
assert old_gap>.15 and new_gap<.04,('Physical case proximity regression',old_gap,new_gap)
out={'candidate':rec['candidate'],'candidate_sha256':rec['candidate_sha256'],'physical_fit_regression':{'original_max_sampled_case_horse_gap_m':old_gap,'candidate_max_sampled_case_horse_gap_m':new_gap,'threshold_m':.04,'old_pass':False,'new_pass':True},'checks':checks,'coverage':'49 whole/half source-gallop poses; each real strap centreline endpoint against evaluated saddle/case, strap versus left leg/skirt, upper body and cloak. Intentional case/saddle fastening overlaps are excluded. No continuous-collision or author appearance acceptance inferred.','author_review':'pending','installed':False}
(O/'saved_attachment_audit.json').write_text(json.dumps(out,indent=2)+'\n')
print('## R135 physical proximity RED/GREEN and 98 real strap endpoint pairs pass; sampled rider/cape contacts zero')
