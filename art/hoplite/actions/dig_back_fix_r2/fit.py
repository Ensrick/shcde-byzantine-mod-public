"""Fit rigid board to actual posed back surfaces; preserve R1 body and tools."""
import bpy,json,sys,math,copy,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(HERE.parent),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common,render_sprites as rs
from render_hoplite_b3 import patch_renderer
patch_renderer(rs,b1,b2);ctx=b1.Ctx();ctx.detach();ctx.turntable.rotation_euler.z=0;b2.attach_spear_to_palm(ctx)
cfg=json.loads((REPO/'art/hoplite/game_ready_r1/sprite_config.json').read_text());cfg['blocks']['dig_private']={'source':'dig_back_fix_r1/dig.json','action':'SharedHuman_Dig_R1_Phases','extras':'dig'}
poses,meta,full=rs.load_block(cfg,'dig_private');extra=rs.DigExtras(ctx,full,poses);shield=ctx.props[b2.SHIELD]
base=Matrix(full['shared_attachment']['shield']['local_matrix_rows']);cache=[]
def tree(obj,inv):
 ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();m=inv@obj.matrix_world
 verts=[m@v.co for v in me.vertices];polys=[tuple(p.vertices) for p in me.polygons];ev.to_mesh_clear();return BVHTree.FromPolygons(verts,polys),verts,polys
for phase,pose in poses.items():
 b1.apply_pose(ctx,pose);extra(phase);chest=ctx.rig.matrix_world@ctx.rig.pose.bones['spine_03'].matrix;inv=chest.inverted()
 objects=[o for o in ctx.skinned if o.name not in b2.INSIDE_HEAD]+[ctx.props[b1.HELMET],extra.shovel]
 body=[tree(o,inv)[0] for o in objects]
 cuirass=tree(bpy.data.objects['Byzantine_Quilted_Cuirass'],inv)[0];anchors=[]
 for x in (-.08,0,.08):
  for y in (-.20,-.10,0,.08):
   pt,n,idx,dist=cuirass.ray_cast(Vector((x,y,-1)),Vector((0,0,1)),2)
   if pt is not None:anchors.append(pt)
 assert len(anchors)>=6,'Back surface selection empty/insufficient'
 cache.append({'phase':phase,'body':body,'body_names':[o.name for o in objects],'anchors':anchors,'chest':chest,'cuirass':cuirass})
localverts=[v.co.copy() for v in shield.data.vertices];polys=[tuple(p.vertices) for p in shield.data.polygons]
def evaluate(local,full=False):
 pts=[local@v for v in localverts];board=BVHTree.FromPolygons(pts,polys);gaps=[];hits=0;coverage=0;contacts=[];bearing=[]
 for c in cache:
  for name,body in zip(c['body_names'],c['body']):
   h=len(board.overlap(body));hits+=h
   if h:contacts.append({'phase':c['phase'],'object':name,'pairs':h})
   if h and not full:return None
  for anchor in c['anchors']:
   point,normal,idx,distance=board.ray_cast(anchor+Vector((0,0,.001)),Vector((0,0,-1)),1)
   if point is not None:gaps.append((c['phase'],(anchor-point).z));coverage+=1
  # Central back-board bearing patch, separate from upper-rim ray proximity.
  for v in (Vector((0,.015,0)),Vector((-.05,.015,.06)),Vector((.05,.015,.06))):
   point=local@v;nearest,normal,index,distance=c['cuirass'].find_nearest(point);bearing.append((c['phase'],distance))
 if not gaps:return None
 return {'hits':hits,'gaps':gaps,'coverage':coverage,'mean_gap':sum(g for _,g in gaps)/len(gaps),'max_gap':max(g for _,g in gaps),'min_gap':min(g for _,g in gaps),'contacts':contacts,'bearing_patch_gaps':bearing,'bearing_mean':sum(g for _,g in bearing)/len(bearing),'bearing_max':max(g for _,g in bearing)}
baseline=evaluate(base,True);assert baseline
fits=[]
# Grid modifies the board about its own center then translates in the spine frame.
for angle in (-30,-20,-10,0,10,20,30,40):
 rot=Matrix.Rotation(math.radians(angle),4,'X')@base.to_3x3().to_4x4()
 for dy in (-.12,-.06,.00,.06,.12,.18,.24,.30):
  for dz in (.00,.04,.08,.12,.16,.20,.24,.28,.32):
   for dx in (-.16,-.12,-.08,-.04,.00,.04):
    local=Matrix.Translation(base.translation+Vector((dx,dy,dz)))@rot;r=evaluate(local)
    if r is not None and r['coverage']>=baseline['coverage']*.70 and r['min_gap']>=.002:
     fits.append((r['bearing_mean']+.5*r['bearing_max']+.1*r['mean_gap'],angle,dx,dy,dz,local,r))
print('FIT_GRID',len(fits),'baseline mean/max',baseline['mean_gap'],baseline['max_gap'],flush=True)
assert fits,'No collision-free close board fit in this search'
best=min(fits,key=lambda t:t[0]);_,angle,dx,dy,dz,local,metrics=best
# Refine all three parameters near the best measured fit.
for a in (angle-5,angle-2.5,angle,angle+2.5,angle+5):
 rot=Matrix.Rotation(math.radians(a),4,'X')@base.to_3x3().to_4x4()
 for y in (dy-.03,dy-.015,dy,dy+.015,dy+.03):
  for z in (dz-.02,dz-.01,dz,dz+.01,dz+.02):
   for x in (dx-.02,dx-.01,dx,dx+.01,dx+.02):
    local=Matrix.Translation(base.translation+Vector((x,y,z)))@rot;r=evaluate(local)
    if r is not None and r['coverage']>=baseline['coverage']*.70 and r['min_gap']>=.003:fits.append((r['bearing_mean']+.5*r['bearing_max']+.1*r['mean_gap'],a,x,y,z,local,r))
_,angle,dx,dy,dz,local,metrics=min(fits,key=lambda t:t[0]);final=evaluate(local,True);assert final['hits']==0
data=json.loads((HERE.parent/'dig_back_fix_r1/dig.json').read_text());action=data['actions'].pop('SharedHuman_Dig_R1_Phases');data['actions']['SharedHuman_Dig_R2_Phases']=action
for c in cache:
 m=ctx.rig.matrix_world.inverted()@c['chest']@local;data['meta']['objects_armature_space_4x4_row_major'][b2.SHIELD][c['phase']-1]=[v for row in m for v in row]
data['meta']['shared_attachment']['shield']={'bone':'spine_03','local_matrix_rows':[list(r) for r in local],'policy':'rigid back mount fitted to actual cuirass surface over all native poses','R1_delta_spine_m':[dx,dy,dz],'R1_rotation_delta_deg':angle}
data['meta']['candidate']='Dig R2 back fit; R1 floating shield rejected; author review pending; not installed'
data['meta']['source']={'path':'art/hoplite/actions/dig_back_fix_r1/dig.json','sha256':meta['sha256']}
(HERE/'dig.json').write_text(json.dumps(data,indent=1)+'\n')
report={'source':meta,'baseline':baseline,'candidate':final,'sampled_poses':15,'anchor_count':sum(len(c['anchors']) for c in cache),'rotation_delta_deg':angle,'translation_delta_spine_m':[dx,dy,dz],'local_matrix_rows':[list(r) for r in local],'body_motion_and_nonshield_tracks_unchanged':True,'fit_candidates':len(fits),'limitations':['Ray gap measured at explicit actual cuirass back anchors; not whole-board contact.','Central bearing patch nearest distances are separate from upper-rim proximity.','Triangle pairs sampled at15 held native poses; continuous collisions and containment not certified.'],'status':'Measured closer fixed mount; visual/author review pending'}
assert data['actions']['SharedHuman_Dig_R2_Phases']==json.loads((HERE.parent/'dig_back_fix_r1/dig.json').read_text())['actions']['SharedHuman_Dig_R1_Phases']
(HERE/'fit_checks.json').write_text(json.dumps(report,indent=2)+'\n');extra.restore()
print('BACK_FIT',json.dumps({'angle':angle,'dx':dx,'dy':dy,'dz':dz,'before_bearing_mean_mm':baseline['bearing_mean']*1000,'after_bearing_mean_mm':final['bearing_mean']*1000,'after_bearing_max_mm':final['bearing_max']*1000,'after_ray_max_mm':final['max_gap']*1000,'hits':final['hits']}),flush=True)
