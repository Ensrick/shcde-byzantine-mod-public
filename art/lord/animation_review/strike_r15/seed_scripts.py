from pathlib import Path
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'strike_r14'
for name in ['prepare.py','build.py','bind_mount.py','verify.py','render.py','render_reverse.py','render_odd.py','package.py','refresh_body.py','exact_entry.py','fit_coupled.py','controls.py']:
 text=(OLD/name).read_text().replace('Lord_R14_','Lord_R15_')
 # Actual source equipment names predate this animation revision.
 for part in ['Lamellar_Torso','Belt','Buckle','Waist_Cushion']:
  text=text.replace('Lord_R15_'+part,'Lord_R14_'+part)
 (ROOT/name).write_text(text)
p=ROOT/'prepare.py';s=p.read_text().replace('range(85)','range(45)').replace('scene.frame_end=84','scene.frame_end=44')
s=s.replace("hip=dq('hips');chest=dq('chest');head=dq('head')", """hip=dq('hips');chest=dq('chest');head=dq('head')
 bend=float(seq(f,[(0,0),(8,0),(20,.35),(34,1),(44,1)]))
 hip=Quaternion((1,0,0),math.radians(8*bend))@hip
 chest=Quaternion((1,0,0),math.radians(28*bend))@chest
 head=Quaternion((1,0,0),math.radians(20*bend))@head""")
# Save a torso-space collision proxy derived from actual armor surfaces.
s=s.replace("armframes[s]=c", """S=rig.pose.bones['upperarm_'+s].head.copy()
  sourceE=source_pose['lowerarm_'+s].translation
  eblend=float(seq(f,[(0,0),(8,0),(28,1),(44,1)]))
  goal=S+(left if s=='l' else -left)*.075+forward*.165-up*.135
  c['elbow_guide_rig']=list(sourceE.lerp(goal,eblend))
  armframes[s]=c""")
s=s.replace("frames.append({'frame':f", """armor,_=gk.world_mesh(bpy.data.objects['Lord_R14_Lamellar_Torso'])
 center=armor.mean(0);body_axes=np.column_stack([left,forward,up]);local=(armor-center)@body_axes
 lower=np.min(local,axis=0);upper=np.max(local,axis=0)
 # Conservative rounded body volume, fitted to real equipped armor extents.
 center=center+body_axes@((lower+upper)*.5)
 radii=(upper-lower)*.5
 proxy={'center':center.tolist(),'axes':body_axes.tolist(),'radii':radii.tolist()}
 frames.append({'torso_proxy':proxy,'frame':f""")
p.write_text(s)
print('Isolated R15 script seed created; protected equipment names retained.')
