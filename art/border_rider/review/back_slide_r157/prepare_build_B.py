import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent
a=json.loads((O/'saved_audit.json').read_bytes());assert a['largest_nearest_upper_back_centerline_gap_m']>.30
files=[O/'build.py',O/'build_A.json',O/'saved_audit.json',O/'native_render.json',O/'forward_shoot_close.gif',O/'forward_shoot_close_phases.jpg']
(O/'FITTING_FAILURE_A.json').write_text(json.dumps({'self_rejection':'Back support driven by cape inflated shaft distance to337mm. Body-clear numeric pass is not fitting acceptance. Whole-back plane fails author closeness/no-bracket requirement. Preserve source/media.','source_sha256':a['source_sha256'],'evidence':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}},indent=2)+'\n',encoding='utf-8')
q=json.loads((O/'back_turn_probe.json').read_bytes());best=q['candidates'][0];assert best['hard_hit_count']==0
s=(O/'build.py').read_text(encoding='utf-8');s=s.replace('import inspect_fitting as read,','import torso_hull\nimport inspect_fitting as read,',1);s=s.replace("sys.path[:0]=[", "sys.path[:0]=[str(O),",1)
start=s.index('settings=');end=s.index("np.savez_compressed(O/'_work/captured_gear_A.npz'",start)
replacement='''settings=SETTINGS;states=[];raw_x=[];raw_y=[];torso_reference=None;side_ref=np.array(r155['shaft_saddle_side_bearing'])
for j in range(241):
 phase=691+j*.5;read.frame(phase);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack_ref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bearing=tr@side_ref+to;lower_z=(tr@bottom_ref+to)[2];delta=r0.T@rot;yaw=math.degrees(math.atan2(delta[1,0],delta[0,0]));local0=port_local;theta0=math.degrees(math.atan2(local0[0],-(local0[1]+.20)));theta=theta0+settings['offset_deg']+settings['slide_gain']*yaw
 hp,ht=torso_hull.hull(bpy.data.objects,geo.world,rot,off);hull=BVHTree.FromPolygons(hp,ht,all_triangles=True);angle=math.radians(theta);direction=np.array([math.sin(angle),-math.cos(angle),0]);center=np.array([0.,-.20,local0[2]]);p,n,k,d=hull.ray_cast(Vector(center+direction*.85),Vector(-direction),1.1);assert p is not None
 p=np.array(p);n=np.array(n)
 if n@direction<0:n=-n
 port=rot@(p+n/np.linalg.norm(n)*.020)+off;sx=(port[0]-bearing[0])/(port[2]-bearing[2]);sy=(port[1]-bearing[1])/(port[2]-bearing[2]);requirements=[sy];world_hull=hp@rot.T+off
 for z in np.linspace(1.58,2.04,40):
  x=bearing[0]+sx*(z-bearing[2]);near=world_hull[(abs(world_hull[:,2]-z)<.04)&(abs(world_hull[:,0]-x)<.08)]
  if len(near):requirements.append((float(near[:,1].max())+.020-bearing[1])/(z-bearing[2]))
 raw_x.append(sx);raw_y.append(max(requirements));states.append((rot,off,bearing,lower_z,theta,yaw))
 if j%40==0:print('## R157 TORSO SLIDE',phase,theta,flush=True)
raw_x=np.array(raw_x);raw_y=np.array(raw_y);weights=np.exp(-np.arange(-9,10,dtype=float)**2/18);weights/=weights.sum();filtered_x=np.convolve(np.pad(raw_x,(9,9),mode='wrap'),weights,mode='valid');filtered_y=np.convolve(np.pad(raw_y,(9,9),mode='wrap'),weights,mode='valid');global_lift=float(np.max(raw_y-filtered_y))+.003;filtered_y+=global_lift
guides=[];bands=[];cuffs=[];motion=[]
for j,(rot,off,bearing,lower_z,theta,yaw) in enumerate(states):
 read.frame(691+j*.5);axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);guides.append(np.array([bottom,bottom+axis]));p,bf,c,cf,info=make_band(bottom,axis,rot,off);bands.append(p);cuffs.append(c);motion.append({'frame':691+j*.5,'bottom':bottom.tolist(),'axis':axis.tolist(),'saddle_side_contact':bearing.tolist(),'back_angle_deg':theta,'torso_yaw_deg':yaw,**info})
assert len(guides)==len(bands)==len(cuffs)==len(motion)==241
(O/'back_support_recipe_B.json').write_text(json.dumps({'settings':settings,'global_y_lift_slope':global_lift,'pivot_reference':side_ref.tolist(),'method':'Anatomical torso back contact throughout turn; actual right saddle-side bearing retained, extra lower shaft pivots along right flank at original lower height. No elbow/cape or per-frame alternate angle in motion driver. Globally smoothed geometric contact, not native rigid-body simulation.'},indent=2)+'\\n',encoding='utf-8')
'''.replace('SETTINGS',repr(best['settings']))
s=s[:start]+replacement+s[end:];s=s.replace('captured_gear_A.npz','captured_gear_B.npz').replace('approved_sling_reference.npz','approved_sling_reference_B.npz').replace('Border_Rider_Back_Slide_R157A.blend','Border_Rider_Back_Slide_R157B.blend').replace('build_A.json','build_B.json');(O/'build_B.py').write_text(s,encoding='utf-8')
for filename in ('audit','render','compose'):
 s=(O/(filename+'.py')).read_text(encoding='utf-8').replace('build_A.json','build_B.json').replace('saved_audit.json','saved_audit_B.json').replace('native_render.json','native_render_B.json').replace('render_A','render_B').replace("+'.gif'","+'_B.gif'").replace("+'_decoded.jpg'","+'_decoded_B.jpg'").replace('forward_shoot_close_phases.jpg','forward_shoot_close_phases_B.jpg')
 if filename=='audit':
  s=s.replace('from streaming_hash import install_streaming_sha','import torso_hull\nfrom streaming_hash import install_streaming_sha');old="anchor_error=max(anchor_error,float(np.linalg.norm(guide[0]-(rot@np.array(row['bottom_reference'])+off))));"
  new="side=np.array(json.loads((O/'back_support_recipe_B.json').read_bytes())['pivot_reference']);at_side=guide[0]+axis*((side[2]-guide[0,2])/axis[2]);anchor_error=max(anchor_error,float(np.linalg.norm(at_side-(rot@side+off))));"
  assert old in s;s=s.replace(old,new).replace('max_bottom_anchor_error_m','max_saddle_side_contact_error_m')
  s=s.replace("if name=='BR_R89_Loop_Fitted_Cloth':", "if name=='BR_R89_Display_Warrior_Part_Upper':")
  s=s.replace("gap=min(float(tree.find_nearest", "hp,ht=torso_hull.hull(bpy.data.objects,geo.world,np.eye(3),np.zeros(3));backtree=BVHTree.FromPolygons(hp,ht,all_triangles=True)\n   gap=min(float(backtree.find_nearest")
  s=s.replace('nearest_upper_back_centerline_gap_m','nearest_torso_back_centerline_gap_m')
 (O/(filename+'_B.py')).write_text(s,encoding='utf-8')
print('B anatomical back-slide source path prepared; A floating failure frozen.')
