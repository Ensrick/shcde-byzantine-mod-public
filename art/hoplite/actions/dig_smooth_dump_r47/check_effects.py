"""Saved actual dirt carry/release/gravity/landing and hidden endpoint checks."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import sha
H=Path(__file__).resolve().parent;ROOT=H.parents[3];old_drop='--old-drop' in sys.argv;record=json.loads((H/('out/motion_native_drop_a.json' if old_drop else 'out/motion_native.json')).read_bytes());p=H/'out/failed_dirt_drop.blend' if old_drop else ROOT/record['scene'];assert sha(p)==record['sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;tool=bpy.data.objects['B3_Shovel'];grains=record['dirt']['grains'];assert len(grains)==14
errors=[];rows=[];visibility={'carried':0,'flying':0,'landed':0};max_contact=0;min_z=1e9;max_loop=0;starts={}
for g in grains:
 o=bpy.data.objects[g['object']];scene.frame_set(1);starts[o.name]=o.matrix_world.copy();assert o.hide_render
for q in range((scene.frame_end-1)*2+1):
 frame=1+q/2;scene.frame_set(int(frame),subframe=frame%1);t=(frame-1)/scene.render.fps;counts={k:0 for k in visibility}
 for g in grains:
  o=bpy.data.objects[g['object']]
  if o.hide_render:continue
  z=min((o.matrix_world@v.co).z for v in o.data.vertices);min_z=min(min_z,z)
  if t<g['release_s']-1e-8:
   counts['carried']+=1;err=(o.matrix_world.translation-tool.matrix_world@Vector(g['local_blade_center'])).length;max_contact=max(max_contact,err)
   if err>2e-4:errors.append({'frame':frame,'object':o.name,'check':'carry_socket','error_m':err})
  elif t<g['release_s']+g['flight_s']:
   counts['flying']+=1
   local=tool.matrix_world.inverted()@o.matrix_world.translation
   if abs(local.x)<.13 and .85<local.z<1.12 and local.y<-.04:errors.append({'frame':frame,'object':o.name,'check':'dirt_below_solid_blade_before_edge_exit','local_center':list(local)})
  else:counts['landed']+=1
  # Dirt is below ground while being collected; flying/landed grains must clear it.
  if t>=g['release_s'] and z<-.0002:errors.append({'frame':frame,'object':o.name,'check':'floor','bottom_m':z})
 for k,v in counts.items():visibility[k]+=v
 rows.append({'frame':frame,'t':t,'visible':counts})
scene.frame_set(scene.frame_end)
for g in grains:
 o=bpy.data.objects[g['object']];M=starts[o.name];max_loop=max(max_loop,max(abs(o.matrix_world[i][j]-M[i][j]) for i in range(4) for j in range(4)));assert o.hide_render
if max_loop>2e-5:errors.append({'check':'dirt_loop','error':max_loop})
checks={'actual_carry_visible':visibility['carried']>0,'actual_release_flight_visible':visibility['flying']>0,'actual_landed_dirt_visible':visibility['landed']>0,'dirt_endpoints_hidden_and_same':max_loop<2e-5,'gravity_recorded':all(g['gravity_m_s2']==9.81 for g in grains),'mass_stays_left_of_unit':all(g['landing'][0]>.35 for g in grains)}
r={'passed':not errors and all(checks.values()),'checks':checks,'scene':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'rows':rows,'failures':errors,'grain_count':len(grains),'sample_count':len(rows),'visible_grain_samples':visibility,'max_carried_center_error_m':max_contact,'minimum_loaded_soil_bottom_m':min_z,'dirt_loop_max_error':max_loop,'landing_bounds':{k:[min(g['landing'][i] for g in grains),max(g['landing'][i] for g in grains)] for i,k in enumerate('xyz')},'scope':'All saved full/half times, real grain vertices/visibility/transforms and attachment. Loaded dirt may be underground; flight/landed mass stays above ground. Grain centers must exit blade footprint before passing below its back. Authored edge impulse plus measured blade velocity; not a full dirt/blade contact simulation or persistent terrain.'};(H/('out/effects_drop_red.json' if old_drop else 'out/effects_checks.json')).write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('EFFECTS_CHECK',r['passed'],len(errors),max_contact,max_loop,flush=True)
if not r['passed']:raise RuntimeError('Saved dirt check refusal')
