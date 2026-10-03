"""Bounded whole-arm low/high fit on the accepted middle pose; no mesh edits."""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'plume_motion_r3';sys.path.insert(0,str(HERE.parent/'transition_cloth_r1'))
from motion_common import Motion,b1,cc
r=json.loads((OLD/'final_receipt.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
m=Motion();pair=r['pairs']['aim'];a=m.sample(pair['body'],pair['prop'],1);axis=a['world'].to_3x3().col[2].normalized();side=axis.cross(Vector((0,0,1))).normalized();records={};failed=[]
for label,degrees in (('low',-6.),('high',6.)):
 candidates=[]
 for pivot_name in ('middle','rear'):
  pivot=a['world']@((cc.GRIPS['r']+cc.GRIPS['l'])*.5 if pivot_name=='middle' else cc.GRIPS['r'])
  q=Quaternion(side,math.radians(degrees));world=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-pivot)@a['world']
  for fraction in (1.,.75,.5,0.):
   palms={s:Quaternion(side,math.radians(degrees*fraction)).to_matrix()@a['palms'][s] for s in 'lr'}
   pose,report=m.arms(a['pose'],world,palms,a['poles'],a['refs'],limit=20.)
   if pose is None or any(report.get('contacts',{}).values()):
    failed.append({'label':label,'pivot':pivot_name,'palm_fraction':fraction,'report':report});continue
   steps={n:math.degrees(a['pose'][n][0].rotation_difference(pose[n][0]).angle) for chain in b1.ARMS.values() for n in chain}
   steps={n:min(v,360-v) for n,v in steps.items()};maximum=max(steps.values())
   candidate={'pivot':pivot_name,'palm_fraction':fraction,'pose':{n:[list(q),list(l)] for n,(q,l) in pose.items()},'prop_basis':[list(row) for row in m.prop.matrix_basis], 'report':report,'joint_delta_deg':steps,'maximum_joint_delta_deg':maximum,'pitch_delta_deg':degrees,'actual_elevation_deg':math.degrees(math.asin(world.to_3x3().col[2].normalized().z))}
   candidates.append((maximum+2*(1-fraction),candidate));print('AIM FIT',label,pivot_name,fraction,maximum,flush=True)
 assert candidates,('No bounded aim fit',label)
 records[label]=min(candidates,key=lambda row:row[0])[1]
out={'source':r['candidate'],'source_sha256':r['candidate_sha256'],'middle_pair':pair,'variants':records,'rejected':failed,'source_elevation_deg':math.degrees(math.asin(axis.z)),'limits':'Existing R24 20-degree wrist diagnostic cap, +/-65 forearm twist, 15–145 elbow flexion. No finger/mesh/stance edits.'}
(HERE/'aim_targets.json').write_text(json.dumps(out,indent=2));print('LOW/HIGH TARGETS SAVED',flush=True)
