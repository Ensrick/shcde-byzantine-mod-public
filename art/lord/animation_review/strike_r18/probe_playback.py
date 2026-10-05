"""Compact reopened failure diagnostics while a dense audit runs."""
from pathlib import Path
p=Path(__file__).with_name('verify_girdle.py');code=p.read_text().split('\nrows=[];failures=')[0];exec(compile(code,str(p),'exec'))
records=[]
for f in (0,8,12,12.125,12.5,16,16.125,18,20,24,24.125,28,36,44,52,80,108):
 scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();clock=f
 u=.5*s5(clock/24) if clock<=24 else .5+.5*s5((clock-24)/20) if clock<=44 else 1. if clock<=52 else 1-s5((clock-52)/56)
 sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4);sockets['l'][2]=weaponLocal[:,2].min()+.045;sockets['r'][2]-=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
 obs={};issues=[]
 try:guard.structural();obs=observe(weapon.matrix_world.copy());equipped_observation(obs)
 except MotionRejected as e:issues.append(str(e))
 helmets={o.name:len(gk.world_bvh(weapon).overlap(gk.world_bvh(o))) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Lord_Helmet_') and not o.hide_render}
 skirtPairs=len(gk.world_bvh(bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt']).overlap(gk.world_bvh(bpy.data.objects['Male_Peasant_Legs'])))
 row=dict(frame=f,issues=issues,arms=obs,helmets=helmets,skirt_pairs=skirtPairs);records.append(row);print('## probe',f,issues,'helmet',sum(helmets.values()),'skirt',skirtPairs,'palms',[(s,round(obs[s]['palm_error_mm'],3)) for s in obs],flush=True)
(OUT/'playback_probe.json').write_text(json.dumps(records,indent=2))
