"""Read-only anatomical orientation evidence; native bone positions vs display."""
import sys,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/stowed_lance_r144'))
import inspect_fitting as read,geometry_reader as geo
def main():
 bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes());row=next(r for r in bank['actions'] if r['id']=='standing_aim_0');source=R/row['candidate'];assert read.sha(source)==row['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];results=[]
 for f in (691,751,791):
  read.frame(f);points={}
  for name in ('spine_03','neck_01','Head','clavicle_l','clavicle_r','upperarm_l','upperarm_r','hand_l','hand_r'):
   bone=rig.pose.bones[name];points[name]={'head':list(rig.matrix_world@bone.head),'tail':list(rig.matrix_world@bone.tail),'axes':[[float(v) for v in (rig.matrix_world.to_3x3()@bone.matrix.to_3x3()).col[i]] for i in range(3)]}
  h={name:list(horse.matrix_world@horse.pose.bones[name].head) for name in ('Body','Head','Neck1','Back')}
  strap,_=geo.world(read.obj('BR_Spear_Strap'));body,_=geo.world(read.obj('Warrior_Part_Upper'))
  results.append({'frame':f,'native_rider_bones':points,'native_horse_bones':h,'upper_strap_reference':strap[:12].mean(0).tolist(),'display_body_bounds':[body.min(0).tolist(),body.max(0).tolist()],'native_bone_caveat':'Captured display shapes are the render authority; original bone positions are diagnostic only and must not be assumed to match them.'})
 (O/'reference_frame.json').write_text(json.dumps({'source':row['candidate'],'source_sha256':row['candidate_sha256'],'phases':results,'visual_identification':'Horse front is -Y. At forward-shooting reference frame691 torso begins turned to +X; original upper-strap fitting changes yaw by about -74 degrees at751.'},indent=2)+'\n',encoding='utf-8')
 assert read.sha(source)==row['candidate_sha256']
 print('## R146 anatomical frame evidence recorded',flush=True)
if __name__=='__main__':main()
