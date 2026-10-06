"""Print the Lord's native arm limits (degrees) next to the R21 values (read-only)."""
import bpy,json,math,sys
from pathlib import Path
P=Path(__file__).parent;cal=json.loads((P.parent/'strike_r15/targets_early_shoulder.json').read_text())['frames'][0]['arms']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
params=[('Shoulder',0),('Shoulder',1),('Shoulder',2),('Elbow',0),('Forearm',1),('Wrist',0),('Wrist',2)]
for s in 'lr':
 names=cal[s]['setup']['names']
 for key,i in params:
  pb=rig.pose.bones[names[key]];c=next(c for c in pb.constraints if c.type=='LIMIT_ROTATION');a='xyz'[i]
  vals=[]
  for f in (0,40,60,100):
   scene.frame_set(f);vals.append(round(math.degrees(pb.rotation_euler[i]),1))
  print('## limit',s,key,a,'range',round(math.degrees(getattr(c,'min_'+a)),1),round(math.degrees(getattr(c,'max_'+a)),1),'R21 at 0/40/60/100',vals,flush=True)
