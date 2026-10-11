"""Native guided leather, two warmup shooting cycles, retain third untouched.

Body bearing goals keep a rifle sling on the torso rather than letting the
entire loop slip off. The free spans to the cuffs have no intermediate goals.
No smoothing, blending to a rest shape or hand-authored jiggle after simulation.
"""
import sys,os,json
from pathlib import Path
O=Path(__file__).resolve().parent;sys.path.insert(0,str(O))
text=(O/'build_supported.py').read_text(encoding='utf-8');text=text.replace("exec(compile(source,str(O/'build_physics.py'),'exec'))",'');exec(compile(text,str(O/'build_supported.py'),'exec'))
start=source.index(' for j in range(120):\n  read.frame(691+j);cur=')
end=source.index(' # Actual moving collision duplicates.',start)
source=source[:start]+''' cached=np.load(O/'_work'/('native_C_'+ident+'.npz'));targets=list(cached['targets']);bottoms=list(cached['bottom']);axes=list(cached['axis']);rf=cached['faces'].tolist()
 original_c=json.loads((O/(ident+'_build_C.json')).read_bytes());pole_contacts=original_c['pole_contacts']
 assert len(targets)==120
 for j in range(120):
  read.frame(691+j)
  for n in collider_names:
   pp,tt=geo.world(bpy.data.objects[n]);colliders[n].append(pp);faces[n]=tt
  if j%30==0:print('## COLLIDERS',ident,j,flush=True)
'''+source[end:]
source=source.replace("pin.add(list(range(13*3,16*3)),.70,'REPLACE')","pin.add(list(range(4*3,(len(ob.data.vertices)//3-5)*3)),.50,'REPLACE');pin.add(list(range(13*3,16*3)),1.,'REPLACE')")
source=source.replace('s.pin_stiffness=1.;','s.pin_stiffness=5.;')
source=source.replace('mod.point_cache.frame_end=PREROLL+120','mod.point_cache.frame_end=PREROLL+360-1')
# Replace both proxy and cloth target clock paths with periodic chronological
# keys. The source actor clock itself remains byte-identical.
for expression in ('ob.data.shape_keys','keys'):
 block=f"{expression}.eval_time=1190;{expression}.keyframe_insert('eval_time',frame=PREROLL+119)"
 assert source.count(block)==1
 repl='\n  ' if expression!='keys' else '\n '
 content=f"for cycle in range(3):\n{'   ' if expression!='keys' else '  '}{expression}.eval_time=0;{expression}.keyframe_insert('eval_time',frame=PREROLL+120*cycle);{expression}.eval_time=1190;{expression}.keyframe_insert('eval_time',frame=PREROLL+120*cycle+119)"
 source=source.replace(block,repl+content)
source=source.replace('sc.frame_end=PREROLL+119;native=[]','sc.frame_end=PREROLL+359;native=[]')
source=source.replace('range(1,PREROLL+120)','range(1,PREROLL+360)')
source=source.replace('if f>=PREROLL:native.append(p.copy())','if f>=PREROLL+240:native.append(p.copy())')
source=source.replace("native_C_'+ident+'.npz","native_D_'+ident+'.npz")
source=source.replace("cached=np.load(O/'_work'/('native_D_'+ident+'.npz'))","cached=np.load(O/'_work'/('native_C_'+ident+'.npz'))")
source=source.replace('_Gravity_R153C.blend','_Gravity_R153D.blend').replace("ident+'_build_C.json'","ident+'_build_D.json'")
# Restore actual seed provenance input (only output path changes).
source=source.replace("original_c=json.loads((O/(ident+'_build_D.json')).read_bytes())","original_c=json.loads((O/(ident+'_build_C.json')).read_bytes())")
source=source.replace("'native_cloth_frames':PREROLL+120-1","'native_cloth_frames':PREROLL+360-1,'warmup_shooting_cycles':2,'guided_body_weights':.50,'pin_stiffness':5.")
source=source.replace('Native Blender Cloth sling: gravity, collisions, cuff pins only. Pole: uniform rigid rod gravity torque + compliant damped support (explicit numerical integration), fixed right-flank heel. Not coupled Bullet/cloth.','Native Blender Cloth sling: gravity, actual moving collision surfaces, cuff pins and torso-bearing goals; two warmup action cycles, third retained without filtering. Pole: supported rigid contact projection with damped target response from C; not coupled Bullet/cloth and not a free physical lance simulation.')
exec(compile(source,str(O/'build_physics.py'),'exec'))
