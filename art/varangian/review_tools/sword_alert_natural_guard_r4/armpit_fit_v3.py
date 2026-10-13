"""Bounded right underarm mail fitting, separate from unchanged hand/rig payload."""
import bpy,json,math
from mathutils import Vector,Matrix
import geometry
NAME='R4 fitted right armpit'
def smooth(x):
 x=max(0,min(1,x));return x*x*(3-2*x)
def install(rig,path):
 o=bpy.data.objects['Varangian_Armour_Torso'];assert not o.data.shape_keys or NAME not in o.data.shape_keys.key_blocks
 v,t,w=geometry.surface(o.name);elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;support={}
 categories={}
 seed={i for i,p in enumerate(v) if (p-elbow).length<.20 and 1.<p.z<1.255 and geometry.deform_armweight(w[i],'r')>=.08 and geometry.deform_armweight(w[i],'l')<=.001}
 primitive={i for tri in t if any(j in seed for j in tri) for i in tri}
 for i,p in enumerate(v):
  if (p-elbow).length>=.225 or not 1.<p.z<1.255:continue
  fade=smooth((.20-(p-elbow).length)/.01)*smooth((p.z-1.)/.035)*smooth((1.255-p.z)/.045)
  right=geometry.deform_armweight(w[i],'r');left=geometry.deform_armweight(w[i],'l')
  if right>=.08 and left<=.001 and i in primitive:
   sleevefade=smooth((.225-(p-elbow).length)/.005)*smooth((p.z-1.)/.035)*smooth((1.255-p.z)/.045)
   d=-.05195*smooth((p.x+.245)/.095)*sleevefade;category='sleeve_outward'
  elif right+left<=.01 and p.x<-.07 and (p-elbow).length<.20:
   d=.04495*smooth((-p.x-.07)/.065)*fade*smooth((p.y+.16)/.055)*smooth((.21-p.y)/.045);category='body_underarm_inward'
  else:continue
  if abs(d)>1e-7:support[i]=Vector((d,0,0));categories[str(i)]=category
 assert support and len(support)<900 and 'body_underarm_inward' in categories.values()
 if not o.data.shape_keys:o.shape_key_add(name='Basis')
 key=o.shape_key_add(name=NAME);key.value=1;original=[p.co.copy() for p in key.data];cols={i:[] for i in support};eps=.005
 for a in range(3):
  for i in support:key.data[i].co=original[i]+Vector(tuple(eps if q==a else 0 for q in range(3)))
  o.data.shape_keys.update_tag();o.update_tag(refresh={'DATA'});o.data.update();bpy.context.view_layer.update();nv,_,_=geometry.surface(o.name)
  for i in support:cols[i].append((nv[i]-v[i])/eps)
  for i in support:key.data[i].co=original[i]
  o.data.shape_keys.update_tag();o.update_tag(refresh={'DATA'});o.data.update();bpy.context.view_layer.update()
 delta={}
 for i,d in support.items():
  J=Matrix(cols[i]).transposed();assert abs(J.determinant())>.02;change=J.inverted()@d;key.data[i].co=original[i]+change;delta[str(i)]=list(change)
 o.data.shape_keys.update_tag();o.update_tag(refresh={'DATA'});o.data.update();bpy.context.view_layer.update();nv,_,_=geometry.surface(o.name);error=max((nv[i]-v[i]-d).length for i,d in support.items());maximum=max((nv[i]-v[i]).length for i in support);print('FITTING_NATIVE_RESIDUAL',error,maximum,'SUPPORT',len(support),'RAW',len(o.data.vertices),'EVALUATED',len(v),'MODIFIERS',[(m.name,m.type) for m in o.modifiers],flush=True);assert error<2e-5 and maximum<=.052001
 r={'mesh':o.name,'new_shape_key':NAME,'local_delta':delta,'source_world':{str(i):list(v[i]) for i in support},'requested_world_deltas':{str(i):list(d) for i,d in support.items()},'original_coordinates':{str(i):list(original[i]) for i in support},'maximum_world_displacement_m':maximum,'world_delta_error_m':error,'support_vertices':len(support),'categories':categories,'support':{'right_arm_weight_min':.08,'pure_body_arm_weight_max':.01,'pure_body_max_inward_m':.045,'left_arm_weight_max':.001,'elbow_seed_radius_m':.20,'sleeve_primitive_max_radius_m':.225,'world_z':[1.,1.255],'maximum_world_offset_m':.052},'before_elbow_contacts':None,'after_elbow_geometry':geometry.elbow_report(rig),'limits':['One static candidate garment corrective for the quiet alert guard; no new weights/topology/wrist/fingers.','Complete sampled contact and multi-angle visual tests required; not general fitting across other animations.']};path.write_text(json.dumps(r,indent=2)+'\n');return r
