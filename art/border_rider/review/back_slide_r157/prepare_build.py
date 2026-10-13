"""Build on inspected protected actor+strap recipe, replace clearance dodge entirely."""
from pathlib import Path
import json
O=Path(__file__).resolve().parent;R=O.parents[3];old=R/'art/border_rider/review/soft_sling_shot_r156';probe=json.loads((O/'back_plane_probe.json').read_bytes());choice=probe['candidates'][0];assert choice['hard_hit_count']==0
s=(old/'build_B.py').read_text(encoding='utf-8');s=s.replace("sys.path[:0]=[str(P)","sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),str(P)")
start=s.index('guides=[];bands=[];cuffs=[];motion=[];previous=None\n');end=s.index("np.savez_compressed(O/'_work/captured_gear_B.npz'",start)
replacement='''settings=SETTINGS;states=[];raw_slopes=[]
for j in range(241):
 phase=691+j*.5;read.frame(phase);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);tr,to,_=body_frame.fit(tack_ref,geo.world(bpy.data.objects['BR_R89_Display_BR_Tack'])[0]);bottom=tr@bottom_ref+to;base=tr@axis_ref;sx=base[0]/base[2]+settings['right_slope_offset'];hp,ht=envelope.body_hull(bpy.data.objects,geo.world,rot,off);world_hull=hp@rot.T+off;hull=BVHTree.FromPolygons(world_hull,ht,all_triangles=True);requirements=[]
 for z in np.linspace(1.55,2.12,48):
  x=bottom[0]+sx*(z-bottom[2]);p,n,k,d=hull.ray_cast(Vector((x,1.2,z)),Vector((0,-1,0)),2.0)
  if p is not None:requirements.append(((p.y+settings['back_gap_m']-bottom[1])/(z-bottom[2]),z))
  if 1.62<=z<=2.04:
   near=world_hull[(abs(world_hull[:,2]-z)<.045)&(world_hull[:,0]<.03)]
   if len(near):requirements.append(((float(near[:,1].max())+settings['back_gap_m']-bottom[1])/(z-bottom[2]),z))
 sy,height=max(requirements) if requirements else (base[1]/base[2],1.965);states.append((rot,off,bottom,sx,height));raw_slopes.append(sy)
 if j%40==0:print('## R157 BACK SURFACE',phase,flush=True)
raw_slopes=np.array(raw_slopes);weights=np.exp(-np.arange(-9,10,dtype=float)**2/18);weights/=weights.sum();filtered=np.convolve(np.pad(raw_slopes,(9,9),mode='wrap'),weights,mode='valid');global_lift=float(np.max(raw_slopes-filtered))+.002;slopes=filtered+global_lift
assert np.all(slopes>=raw_slopes),'Filtered line must remain behind measured back'
guides=[];bands=[];cuffs=[];motion=[]
for j,(rot,off,bottom,sx,height) in enumerate(states):
 read.frame(691+j*.5);axis=np.array([sx,slopes[j],1.]);axis/=np.linalg.norm(axis);guides.append(np.array([bottom,bottom+axis]));p,bf,c,cf,info=make_band(bottom,axis,rot,off);bands.append(p);cuffs.append(c);motion.append({'frame':691+j*.5,'bottom':bottom.tolist(),'axis':axis.tolist(),'back_support_height':height,'raw_back_slope':float(raw_slopes[j]),'filtered_back_slope':float(slopes[j]),**info})
assert len(guides)==len(bands)==len(cuffs)==len(motion)==241
(O/'back_support_recipe.json').write_text(json.dumps({'settings':settings,'global_filter_lift_slope':global_lift,'method':'Whole torso/cape back-support tangent, globally smoothed. Elbow and forearm are excluded from the driving envelope; no per-frame alternative angle is chosen. Not free native rigid-body physics.','source_pose_count':241},indent=2)+'\\n',encoding='utf-8')
'''.replace('SETTINGS',repr(choice['settings']))
s=s[:start]+replacement+s[end:];s=s.replace('R156_','R157_').replace('## R156','## R157').replace('Border_Rider_Forward_Soft_Sling_R156B.blend','Border_Rider_Back_Slide_R157A.blend').replace('captured_gear_B.npz','captured_gear_A.npz').replace('approved_sling_reference_B.npz','approved_sling_reference.npz').replace('build_B.json','build_A.json')
s=s.replace('Smooth coherent centerline surface-guided strap with parallel transported cross-section; guided rigid pole within approved right-side saddle region. Not native free leather or coupled rigid-body physics.','Smooth body-surface support path with fixed right saddle-side bottom and continuous globally filtered sliding across the back. No elbow-driven per-pose alternate axes. Fitted geometric contact, not free native physical simulation.')
(O/'build.py').write_text(s,encoding='utf-8')
for original,new in (('audit_B.py','audit.py'),('render_B.py','render.py'),('compose_B.py','compose.py')):
 s=(old/original).read_text(encoding='utf-8');s=s.replace("sys.path[:0]=[", "sys.path[:0]=[str(R/'art/border_rider/review/soft_sling_shot_r156'),",1) if original!='compose_B.py' else s
 s=s.replace('R156_','R157_').replace('## R156','## R157').replace('build_B.json','build_A.json').replace('saved_audit_B.json','saved_audit.json').replace('native_render_B.json','native_render.json').replace('render_B','render_A').replace('_decoded_B.jpg','_decoded.jpg').replace('_phases_B.jpg','_phases.jpg').replace("+'_B.gif'","+'.gif'")
 (O/new).write_text(s,encoding='utf-8')
print('R157 back-driven builder/audit/render prepared; protected original action retained.')
