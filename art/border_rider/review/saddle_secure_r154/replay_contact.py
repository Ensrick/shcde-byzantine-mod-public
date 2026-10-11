"""Recover native cape cache after the bounded G post-fit timeout.

Use actual fitted band row centers, not raw seed metadata. The recorded native
cloth vertices are unfiltered. Only the new accessory is surface-fitted.
"""
import json,hashlib
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def bake(m,states):
 old=bpy.data.objects['BR_R89_Loop_Fitted_Cloth'];path=m.O/'_work'/('native_cape_'+m.IDENT+'.npz');cache=np.load(path);native=cache['native'];assert native.shape==(120,735,3)
 # Verify the cached goal inputs against the actual protected source, including
 # start, draw, recovery and end. Original cape data remains unchanged.
 probe=old.copy();probe.data=old.data.copy();bpy.context.scene.collection.objects.link(probe);probe.hide_render=True
 for mod in probe.modifiers:mod.show_viewport=False;mod.show_render=False
 for j in (0,15,30,45,60,75,90,105,119):
  m.read.frame(691+j);p,_=m.geo.world(probe);assert np.max(abs(p-cache['goals'][j]))<1e-6,('Changed native cache input',m.IDENT,j)
 bpy.data.objects.remove(probe,do_unlink=True)
 new=old.copy();new.data=old.data.copy();new.animation_data_clear();bpy.context.scene.collection.objects.link(new);new.name='R154_Cape_Saddle_Contact';new.shape_key_clear();new.data.vertices.foreach_set('co',np.asarray(native[0],np.float32).ravel());m.keyed(new,native,bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys);new.hide_render=False;new.visible_camera=True
 maxmove=0.
 for j in range(120):
  m.read.frame(691+j);cp,ct=m.geo.world(new);tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);rot,off,_=m.body_frame.fit(m.REF,m.geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);center=rot@np.array([0,-.20,1.85])+off;rows=states['sling'][j].reshape(-1,6,3).copy()
  # Whole row translation retains the coherent cross section, width/thickness
  # and end cuffs. This does not independently project/deform strap corners.
  for i in range(1,len(rows)-1):
   c=rows[i].mean(0);near,n,k,d=tree.find_nearest(Vector(c));near=np.array(near);n=np.array(n)
   if n@(near-center)<0:n=-n
   if (c-near)@n<.019 and d<.12:
    delta=near+n*.020-c;rows[i]+=delta;maxmove=max(maxmove,float(np.linalg.norm(delta)))
  states['sling'][j]=rows.reshape(-1,3)
  if j%30==0:print('## CACHED CAPE BAND CONTACT',m.IDENT,j,'max row shift',round(maxmove,4),flush=True)
 info=json.loads((m.O/(m.IDENT+'_cape_contact.json')).read_bytes());info.update({'native_cache_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'cached_native_goal_pose_checks':9,'accessory_fit':'Actual existing coherent band row centers projected to evaluated native cape; original width/thickness/end cuffs retained. Native cape samples not filtered.','largest_band_row_shift_m':maxmove,'limits':'G cache contains cape/goal/pin samples, not the original pole collider arrays; H reconstructs the same deterministic protected-source pole fit, records it, and requires independent saved contact review. No new coupled physics or installation claim.'})
 (m.O/(m.IDENT+'_cape_replay_H.json')).write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
 np.savez_compressed(m.O/'_work'/('captured_gear_H_'+m.IDENT+'.npz'),**states)
 return new,info
