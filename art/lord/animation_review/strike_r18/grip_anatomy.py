from pathlib import Path
p=Path(__file__).with_name('author.py');exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
for s in 'lr':
 print('## digits',s,[n for n in rig.pose.bones.keys() if 'thumb' in n and n.endswith(s)],flush=True)
 thumb=rig.pose.bones['thumb_03_'+s].head;pinky=rig.pose.bones['pinky_03_'+s].head
 T=(thumb-pinky).normalized();D=(rig.pose.bones['index_01_'+s].head-rig.pose.bones['hand_'+s].head).normalized()
 H=sourceHands[s][1];Q=sourceR;w=Q[:,2]
 print('## thumb-to-pinky',s,list(T),float(np.array(T)@w),'finger-long',float(np.array(D)@w),flush=True)
_,N,O=hull(gk.world_mesh(torso)[0]);print('## hull planes',len(N),len(guideIds),flush=True)
