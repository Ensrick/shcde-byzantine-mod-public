from pathlib import Path
import numpy as np,json,sys
H=Path('art/mameluke/design_r53');W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r53';D.mkdir(exist_ok=True)
cap=np.load(W/'capture.npz');loop=np.load(W/'native_physics_loop_r51j.npz');part=np.load(W/'rigid_partition_r51j.npz');hw=np.load(W/'horse_weights.npz');body=cap['collider_Horse'];P=loop['Cataphract_R7_Hind_Quarter_Armor'];rig=part['rigid_R7'];B0=body[0]
print('shapes',body.shape,P.shape,'horseweights',[(k,hw[k].shape) for k in hw.files])
spine=(np.abs(B0[:,0])<.075)&(B0[:,1]>.05)&(B0[:,1]<.65)&(B0[:,2]>1.25)&(hw['upper_leg']<.1)&(hw['lower_leg']<.1)
print('spine anchor points',spine.sum())
rows=[];local=[];localbody=[]
def fit(A,B):
 ca=A.mean(0);cb=B.mean(0);U,S,Vt=np.linalg.svd((A-ca).T@(B-cb));R=Vt.T@np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))])@U.T;return R,cb-R@ca
for k in range(32):
 R,t=fit(B0[spine],body[k,spine]);q=(P[k]-t)@R;b=(body[k]-t)@R;local.append(q);localbody.append(b)
 region=(q[:,1]>.15)&(q[:,1]<.8)
 rows.append({'phase':k,'rigid_top_max_z':float(q[region&rig,2].max()),'free_top_max_z':float(q[region&~rig,2].max()),'free_above_1_25':int((region&~rig&(q[:,2]>1.25)).sum()),'horse_hind_max_z':float(b[(b[:,1]>.15)&(b[:,1]<.8),2].max())})
np.savez_compressed(D/'rump_inspection.npz',local=np.array(local),body_local=np.array(localbody),rigid=rig,spine_indices=np.where(spine)[0]);(H/'rump_inspection.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows))
from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(1200,840),(30,31,35));dr=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for j,k in enumerate((0,4,8,12,16,20,24,28)):
 x,y=(j%4)*300,(j//4)*420;b=localbody[k];q=local[k]
 def xy(p):return (int(x+25+(p[1]+.1)*230),int(y+390-(p[2]-.45)*280))
 for p in b[::3]:
  if -.1<p[1]<.9:dr.point(xy(p),fill=(125,125,130))
 for i,p in enumerate(q):dr.ellipse((*np.subtract(xy(p),1),*np.add(xy(p),1)),fill=(230,185,40) if rig[i] else (20,175,210))
 dr.text((x+5,y+5),f'phase {k:02d}: top gold / cloth cyan',font=font,fill='white')
im.save(D/'side_geometry_diagnostic.png')
