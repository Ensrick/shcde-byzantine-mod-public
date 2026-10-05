from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
for t in (0,.25,.5,.75,1):
 body_at(t)
 up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized()
 delta=rig.pose.bones['spine_03'].matrix.to_quaternion()@sourceChest.to_quaternion().inverted()
 print('## Body',t,'up',list(up),'worldChestDeltaEuler',list(map(lambda v:round(math.degrees(v),2),delta.to_euler())),'pelvis',list(rig.pose.bones['pelvis'].head),flush=True)
