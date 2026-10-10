"""Actual saved control paths distinguish larger fast adjustment from baseline."""
import bpy,json,hashlib,math
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_adjustment_idles_r2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def poses(path,end):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];out=[]
 for i in range(end*2+1):
  f=i/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();out.append({n:r.pose.bones[n].matrix_basis.to_quaternion().copy() for n in ['upperarm_l','lowerarm_l','upperarm_r','lowerarm_r']})
 return out
def angle(a,b):
 q=a.rotation_difference(b);return math.degrees(2*math.atan2(math.sqrt(q.x*q.x+q.y*q.y+q.z*q.z),abs(q.w)))
def measure(p,base,n):
 excursions=[angle(row[n],base[n]) for row in p];speed=[angle(p[i][n],p[i-1][n])*60 for i in range(1,len(p))]
 return {'max_local_excursion_deg':max(excursions),'max_half_frame_speed_deg_per_s':max(speed)}
old=R/'art/varangian/review/sword_fidget_idle_r1/candidate.blend';assert sha(old)=='04b5cc48d8877ef2d7b6babf88ae2f3c1a585c27097a6be96165be4fd4a2e0fb';p=poses(old,120);base=p[0];baseline={a:measure(p,base,'lowerarm_'+side) for a,side in [('shield','l'),('sword','r')]};records={}
for action,side,other in [('shield','l','r'),('sword','r','l')]:
 d=O/action;receipt=json.loads((d/'build_receipt.json').read_text(encoding='utf-8'));assert sha(d/'candidate.blend')==receipt['candidate_sha256'];p=poses(d/'candidate.blend',90);m=measure(p,p[0],'lowerarm_'+side);separate=max(angle(row[n],p[0][n]) for row in p for n in ['upperarm_'+other,'lowerarm_'+other]);assert separate<.01
 assert m['max_local_excursion_deg']>2*baseline[action]['max_local_excursion_deg'];assert m['max_half_frame_speed_deg_per_s']>2*baseline[action]['max_half_frame_speed_deg_per_s']
 check=json.loads((d/'manifest.json').read_text(encoding='utf-8'));contacts={cat:{t:max(x['contacts'][cat][t] for x in check['rows']) for t in check['rows'][0]['contacts'][cat]} for cat in ['weapon','shield']};cloakmax=max(v for row in check['rows'] for part in row['contacts']['cloak'].values() for k,v in part.items() if k!='minimum_z')
 records[action]={'candidate_sha256':receipt['candidate_sha256'],'actual_active_forearm':m,'other_arm_local_excursion_deg':separate,'actual_sampled_cloak_triangle_max':cloakmax,'actual_equipment_contact_maxima':contacts,'samples':len(p)}
 assert cloakmax==0,'New cloak/body contact requires repair before rendering'
 assert contacts['weapon']['Varangian_Armour_Torso']==0 and contacts['weapon']['CC0_Head_Only']==0
 assert contacts['shield']['Varangian_Armour_Torso']<=57 and contacts['shield']['Varangian_Armour_BG']<=144,'Increased carry contacts require repair'
out={'baseline_sha256':sha(old),'baseline_rejected_smooth_combined':baseline,'red':'Baseline has one combined action; its smaller/slow forearm movement fails requested two-action/larger/quick-adjustment contract.','candidates':records,'status':'QUANTITATIVE_TIMING_SEPARATION_AND_SAMPLE_CONTACT_GATES_PASS_AUTHOR_PENDING','limits':'Larger/faster local excursions and separate arms are measurable; human naturalness/jerkiness remains a visual author verdict. Kinematic cloak; inherited pommel/shield contacts remain open. No containment or continuous collision proof.'}
(H/'REGRESSION.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('ADJUSTMENT_TIMING_REGRESSION_PASS',flush=True)
