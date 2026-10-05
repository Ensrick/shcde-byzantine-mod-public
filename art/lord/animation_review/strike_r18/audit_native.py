from pathlib import Path
p=Path(__file__).with_name('neutral_grasp.py')
exec(compile(p.read_text().split('records=[]')[0],str(p),'exec'))
data=json.loads((OUT/'probe.json').read_text())['records']
print('## weapon parent',weapon.parent,'constraints',[(c.type,c.name) for c in weapon.constraints],flush=True)
for row in data:
 if row['phase'] not in (0,15,30,55,75,100):continue
 u=row['phase']/100;body_at(s5((u-.15)/.85));sockets['r'][2]=originalSockets['r'][2]-.06*s5(u/.4)
 for m in models.values():m.refresh()
 x=np.array(row['values'])
 for i,s in enumerate('lr'):models[s].apply(x[7*i:7*i+7])
 bpy.context.view_layer.update();hands,Q,pos=current(x);W=Matrix(row['weapon_world']);obs=observe(W)
 for s in 'lr':
  pred=hands[s][3]['HandDriver'];actual=np.array(rig.pose.bones['hand_'+s].matrix)
  driver=np.array(rig.pose.bones[cal[s]['setup']['names']['HandDriver']].matrix)
  H=hands[s][2];p=np.array(cal[s]['palm_hand_local_m']);a=np.array(cal[s]['palm_axes']['width_hand_local']);point=H[:3,:3]@p+H[:3,3]
  width=mapped(point+H[:3,:3]@a*.005)-mapped(point-H[:3,:3]@a*.005);width/=np.linalg.norm(width)
  predictedAngle=math.degrees(math.acos(np.clip(abs(width@Q[:,2]),-1,1)))
  print('## audit',row['phase'],s,'drivererr',np.max(np.abs(pred-driver)),'handerr',np.max(np.abs(pred-actual)),'channel',predictedAngle,obs[s]['shaft_channel_deg'],'palm',obs[s]['palm_error_mm'],flush=True)
 for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)
 error=np.max(np.linalg.norm(skin_guide(hands)-gk.world_mesh(skin)[0][guideIds],axis=1))
 print('## skin guide',row['phase'],error*1000,'W saved delta',np.max(np.abs(np.array(weapon.matrix_world)-np.array(W))),flush=True)
