"""Measure a shaft channel from the intact source fist's surface, not glove PCA."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent/'aligned'
data=json.loads((HERE/'calibration.json').read_text());assert sha(bpy.data.filepath)==data['neutral_sha256']
from mathutils.bvhtree import BVHTree
arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms);names={g.index:g.name for g in arms.vertex_groups}
for side,c in data['arms'].items():
 hand=rig.pose.bones['hand_'+side];inv=(rig.matrix_world@hand.matrix).inverted()
 points=[list(inv@bindings.inverse_height(Vector(v))) for v in co]
 keep={v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].endswith('_'+side) and names[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')))>.9}
 tree=BVHTree.FromPolygons(points,[list(p.vertices) for p in arms.data.polygons if set(p.vertices)<=keep])
 row=Vector(c['palm_axes']['width_hand_local']).normalized();native_forward=Vector(c['palm_axes']['long_hand_local']).normalized()
 # MCP heads are staggered down the palm. Their diagonal is a landmark, not
 # the cylinder axis of the source power grip. Start across the palm plane.
 old=(row-native_forward*row.dot(native_forward)).normalized();long=native_forward
 normal=old.cross(long).normalized();origin=Vector(c['palm_hand_local_m'])
 def evaluate(a,b,u,v):
  axis=(old+long*math.tan(math.radians(a))+normal*math.tan(math.radians(b))).normalized()
  r=(long-axis*long.dot(axis)).normalized();n=axis.cross(r).normalized();point=origin+long*u+normal*v
  gaps=[];missing=0;centre_clearance=[]
  for level in [-.024,0,.024]:
   nearest=tree.find_nearest(point+axis*level)
   centre_clearance.append((point+axis*level-nearest[0]).dot(nearest[1]))
   for theta in np.linspace(0,2*math.pi,16,endpoint=False):
    hit=tree.ray_cast(point+axis*level,r*math.cos(theta)+n*math.sin(theta),.055)
    if hit[0] is None:missing+=1
    else:gaps.append(hit[3])
  # Penalize gaps below the actual shaft radius. Prefer an enclosed channel;
  # do not identify a collision-free point outside the fist as its grip.
  score=missing*.00003+sum(max(0,.014-g)**2*8+max(0,g-.025)**2 for g in gaps)+1e-7*(a*a+b*b)
  # Ray hits from INSIDE the solid palm are not a hollow grip. This negative
  # case was caught in the actual rendered probe; occupancy must be external.
  score+=sum(max(0,.010-g)**2*50 for g in centre_clearance)
  if min(centre_clearance)<0 or missing>22:score+=1
  return score,(a,b,u,v),axis,point,gaps,missing,centre_clearance
 best=None
 for a in [-4,0,4]:
  for b in [-24,-12,0,12,24]:
   for u in [-.030,-.020,-.010,0,.010,.020,.030]:
    for v in [-.050,-.040,-.030,-.020,-.010,0,.010,.020,.030,.040,.050]:
     q=evaluate(a,b,u,v)
     if best is None or q[0]<best[0]:best=q
 for step,offset in [(4,.002),(1,.0005)]:
  centre=best[1]
  for da in [-step,0,step]:
   for db in [-step,0,step]:
    for du in [-offset,0,offset]:
     for dv in [-offset,0,offset]:
      q=evaluate(float(np.clip(centre[0]+da,-5,5)),centre[1]+db,centre[2]+du,centre[3]+dv)
      if q[0]<best[0]:best=q
 score,params,axis,point,gaps,missing,centre_clearance=best
 c['palm_hand_local_m']=list(point);c['palm_axes']['width_hand_local']=list(axis)
 c['native_cavity']={'method':'source native fist surface tube ray search','score':score,'missing_rays':missing,
 'minimum_ray_clearance_m':min(gaps),'median_ray_clearance_m':float(np.median(gaps)),
 'channel_vs_knuckle_row_deg':math.degrees(axis.angle(row)),'channel_vs_native_forward_deg':math.degrees(axis.angle(native_forward)),
 'search_parameters':params,'sampled_levels_m':[-.024,0,.024],
 'signed_center_surface_clearance_m':centre_clearance}
 print('## Native shaft channel',side,json.dumps(c['native_cavity']),flush=True)
left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
for s,c in data['arms'].items():
 c['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}
 # Slide the upper grip 100mm down the SAME unmodified handle, retaining 500mm
 # hand spacing. The old open-glove target forced the native right elbow above
 # the guard profile. Do not relax that body constraint to keep its old socket.
 c['shaft_grip_local_z']=.70 if s=='l' else 1.20
 target=bpy.data.objects['Lord_Drawn_Spathion'].matrix_world@Vector((0,0,c['shaft_grip_local_z']))+Vector((0,.040,0))
 c['desired_palm_world']=list(target)
 c['target_palm_rig_preheight']=list(rig.matrix_world.inverted()@bindings.inverse_height(target))
data['weapon_translation_world_m']=[0,.040,0]
data['channel_script_sha256']=sha(F)
(HERE/'channel_calibration.json').write_text(json.dumps(data,indent=2))
