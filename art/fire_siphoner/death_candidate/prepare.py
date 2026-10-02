"""Read human death/kneeling motion in a disposable scene; preserve current finger poses."""
import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ART=HERE.parent.parent;OUT=HERE/'r1';OUT.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions')]
import b1_common as b1,anim_cookbook as ac
ctx=b1.Ctx();rig=ctx.rig;results={}
for name in ('Death01','Fixing_Kneeling'):
 a,first,last=ctx.retarget('UAL1',name);poses=b1.sample(ctx,a,range(first,last+1));landmarks=[]
 for i in (0,min(12,last),min(24,last),last):
  b1.apply_pose(ctx,poses[i]);landmarks.append({'frame':i,'pelvis':list(rig.matrix_world@rig.pose.bones['pelvis'].head),'head':list(rig.matrix_world@rig.pose.bones['Head'].head)})
 results[name]={'range':[first,last],'library':'Quaternius UAL1 Standard','license':'CC0','landmarks':landmarks,'poses':[{k:[list(q),list(l)] for k,(q,l) in p.items()} for p in poses]};print('DEATH DONOR',name,first,last,landmarks,flush=True)
(OUT/'donors.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
