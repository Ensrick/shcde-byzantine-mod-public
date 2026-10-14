from pathlib import Path
import sys,json,importlib.util,bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm
spec=importlib.util.spec_from_file_location('r106_contacts',H.parent/'design_r106/contacts.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
def hand_gear():
 v,t=c.mesh(bpy.data.objects[c.HAND]);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);answer=[]
 for ob in bpy.context.scene.objects:
  if ob.type!='MESH' or ob.hide_render or not any(s in ob.name.lower() for s in ['quiver','fletch','arrow']):continue
  q,u=c.mesh(ob)
  if not len(u) or np.any(q.max(0)<v.min(0)) or np.any(q.min(0)>v.max(0)):continue
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));pts=c.grip_contacts.points(v,t,q,u,pairs)
  if len(pts):answer.append({'object':ob.name,'crossing_points':len(pts)})
 return answer
def run():
 x=arm.open_source();scope=c.install_cuff_scope();rows=[];valid=[]
 for px in [-25,-20,-15,-10,-5]:
  for pz in [-18,-22,-26]:
   values=[px,pz,25,12];data=arm.set_arm(x,values);saber=c.saber_contacts(x);hand=hand_gear();cuff=c.cuff_contacts(scope)
   v=np.array(data['elbow'])-np.array(data['shoulder']);side=float(abs(v[0]));angle=float(np.degrees(np.arccos(-v[2]/np.linalg.norm(v))))
   clear=not hand and all(z['intentional_original_hand_grip'] for z in saber) and cuff[c.f.CUFF]['crossings']==0
   score=float(np.linalg.norm(np.array(data['hand'])-[-.36,-.3,1.56]))+side*.2
   row={'controls':values,**data,'hand_gear':hand,'saber':saber,'cuff':cuff,'upperarm_horizontal_offset_m':side,'upperarm_angle_from_down_deg':angle,'clear':clear,'score':score};rows.append(row)
   if clear and angle<42:valid.append(row)
   print('## constrained rest fitting',px,pz,'clear',clear,'hand',hand,'saber',saber,'angle',angle,flush=True)
 c.remove_cuff_scope(scope);(H/'clearance_fit.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');assert valid,'No feasible close-arm forward-wrist pose; preserve failure'
 chosen=min(valid,key=lambda r:r['score']);(H/'arm_fit_final.json').write_text(json.dumps(chosen,indent=2),encoding='utf-8');print('## chosen no-twist rest',json.dumps(chosen),flush=True)
if __name__=='__main__':run()
