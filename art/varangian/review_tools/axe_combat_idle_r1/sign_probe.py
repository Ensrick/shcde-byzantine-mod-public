"""Reproduce nearest-face sign failure against actual shaft exit rays, no saves."""
import bpy,sys,json
import numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_combat_idle_r1';sys.path[:0]=[str(H),str(R/'art/tools')]
import grip_enclosure as ge
from grip_proxy import displayed_hand
b=json.loads((O/'build_receipt_a.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(O/b['candidate']),load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];axe=bpy.data.objects[b['weapon_name']];reports=[]
for f in [0,9,24,60,90]:
 sc.frame_set(f);bpy.context.view_layer.update()
 with displayed_hand(bpy.data.objects['Male_Peasant_Arms']) as (proxy,proof):
  s=ge.Shaft(axe,(0,0,0),(0,0,1),.07);co,tris=ge.world_mesh(proxy);reg=ge.region_indices(ge.dominant_groups(proxy),'r');ids=np.concatenate([reg['palm'],reg['forearm']]);ids=ids[s.in_span(co[ids])];old=s.signed_distance(co[ids]);bad=[]
  for i,sd in zip(ids,old):
   if sd>=-.002:continue
   p=Vector(co[i]);axial=s.axial([p])[0];origin=s.center+s.axis*float(axial);direction=p-origin;radial=direction.length;direction.normalize();hit=s.tree.ray_cast(origin,direction,.25);nearest=s.tree.find_nearest(p);assert hit[0] is not None
   bad.append({'vertex':int(i),'nearest_signed':float(sd),'radial_m':radial,'shaft_exit_m':hit[3],'radial_signed_m':radial-hit[3],'nearest_world':list(nearest[0]),'nearest_normal':list(nearest[1]),'vertex_world':list(p)})
  reports.append({'frame':f,'bad_nearest_signs':bad,'grip':ge.check_enclosure(rig,proxy,axe,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07),'proof':proof})
(O/'sign_probe.json').write_text(json.dumps({'state':'ACTUAL_NATIVE_SIGN_REPRODUCTION','rows':reports,'saved_scene':False},indent=2));print('SIGN_PROBE',[(r['frame'],len(r['bad_nearest_signs'])) for r in reports],flush=True)
