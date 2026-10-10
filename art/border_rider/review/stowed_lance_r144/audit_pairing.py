"""Saved lower-carry / upper-shot phase envelope checks for all 16 aim sources."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O))
import inspect_fitting as read
import geometry_reader as fast
bank=json.loads((O/'fitting_manifest.json').read_bytes());records=[]
reader_error=None
for row in bank['sources']:
 p=R/row['candidate'];assert read.sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
 read.frame(691)
 if reader_error is None:reader_error=fast.verify(read.world,[read.obj(n) for n in ('Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms')]);read.world=fast.world
 gear=[]
 horses=[]
 for f in range(691,811,5):
  read.frame(f);a,t=read.world(bpy.data.objects['R144_Stowed_Lance']);gear.append((f,BVHTree.FromPolygons(a,t,all_triangles=True),a.min(0),a.max(0)))
  h,ht=read.world(read.obj('Kenchoo_Body_CC0_Gaits_PROOF'));horses.append((f,BVHTree.FromPolygons(h,ht,all_triangles=True),h.min(0),h.max(0)))
 horse_crossings=[]
 for gf,gt,gmin,gmax in gear:
  for hf,ht,hmin,hmax in horses:
   if np.any(gmax<hmin) or np.any(gmin>hmax):continue
   pairs=len(gt.overlap(ht))
   if pairs:horse_crossings.append({'gear_frame':gf,'horse_frame':hf,'surface_pairs':pairs})
 read.frame(691);cloth=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)];assert cloth
 upper=[read.obj(n) for n in ('Warrior_Part_Upper','Male_Peasant_Arms','BR_Quiver','VikingShieldWood')]+cloth
 crossings=[];tested=0;broadphase_clear=0
 for f in range(691,812,2):
  read.frame(f);points=[];tris=[];offset=0
  for ob in upper:
   a,t=read.world(ob);points.append(a);tris.append(t+offset);offset+=len(a)
  a=np.vstack(points);t=np.vstack(tris);tree=BVHTree.FromPolygons(a,t,all_triangles=True);lo=a.min(0);hi=a.max(0)
  for gf,gt,gmin,gmax in gear:
   tested+=1
   if np.any(gmax<lo) or np.any(gmin>hi):broadphase_clear+=1;continue
   pairs=len(gt.overlap(tree))
   if pairs:crossings.append({'upper_frame':f,'lower_frame':gf,'surface_pairs':pairs})
 result={'id':row['id'],'saved_candidate_sha256':row['candidate_sha256'],'upper_phases':61,'lower_phases':24,'independent_upper_lower_pairings':tested,'independent_carry_horse_pairings':576,'broadphase_clear':broadphase_clear,'crossings':crossings,'horse_crossings':horse_crossings,'checked_upper_objects':[o.name for o in upper]}
 records.append(result);(O/'independent_pairing.json').write_text(json.dumps({'schema':'r144-saved-independent-carry-shot-pairing/1','records':records,'installed':False,'continuous_coverage':False},indent=2)+'\n',encoding='utf-8',newline='\n')
 assert not crossings and not horse_crossings,(row['id'],'independent carry/shot crossing',crossings,'horse crossing',horse_crossings)
 assert read.sha(p)==row['candidate_sha256'];print('## R144 PAIRING',row['id'],tested,'independent carry/shot combinations clear',flush=True)
