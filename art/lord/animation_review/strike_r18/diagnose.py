from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split("rows=[]\nfor phase")[0],str(p),'exec'))
original=v.copy()
print('## native angles',np.degrees(v).tolist(), 'low',np.degrees(lo).tolist(),'hi',np.degrees(hi).tolist(),flush=True)
for i in range(14):
 vv=v.copy();vv[i]+=math.radians(5);h,Q,pos=current(vv)
 print('## dof',i,'axis',np.round(Q[:,2],3).tolist(),'right dp',np.round(h['r'][0]-entryRight,3).tolist(),flush=True)
for direction in (-1,1):
 for angle in (30,60,90,120):
  v=original.copy()
  for i,s in enumerate('lr'):models[s].apply(v[7*i:7*i+7])
  bpy.context.view_layer.update()
  axis=np.array(Quaternion(pitchAxis,math.radians(angle*direction))@axis0)
  def error(vv):
   hands,Q,pos=current(vv)
   return np.r_[100000*(hands['l'][0]-pos-Q@sockets['l']),10000*(Q[:,2]-axis),100*(hands['r'][0]-entryRight),.01*(vv-original)]
  v,c=bounded_fit(error,v,lo,hi,250)
  for i,s in enumerate('lr'):models[s].apply(v[7*i:7*i+7])
  bpy.context.view_layer.update();hands,Q,pos=current(v);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos)
  obs=observe(W)
  try:guard.structural();equipped_observation(obs);status='PASS'
  except MotionRejected as e:status=str(e)
  print('## FREE axis',angle*direction,'error',math.degrees(math.acos(np.clip(Q[:,2]@axis,-1,1))),'status',status,'change',np.degrees(v-original).round(2).tolist(),flush=True)
