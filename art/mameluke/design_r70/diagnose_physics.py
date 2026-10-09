"""Actual production setup plus a separated cube/floor control fixture."""
from pathlib import Path
import sys,json
H=Path(__file__).resolve().parent;src=H/'simulate_props.py';text=src.read_text()
marker='world=s.rigidbody_world;world.substeps_per_frame=40'
assert text.count(marker)==1
exec(compile(text.split(marker)[0],str(src),'exec'),globals())
cube=mesh('MAM_R70_Control_Cube',[(x,y,z) for x in [-.1,.1] for y in [-.1,.1] for z in [-.1,.1]],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
cube.location=(4,4,2);rigid(cube,'ACTIVE','BOX')
world=s.rigidbody_world;world.substeps_per_frame=40;world.solver_iterations=100;world.point_cache.frame_start=1;world.point_cache.frame_end=121
catalog={'collection':world.collection.name,'collection_hide_viewport':world.collection.hide_viewport,'gravity':list(s.gravity),'fps':s.render.fps,'bodies':[]}
for o in world.collection.objects:
    b=o.rigid_body
    catalog['bodies'].append({'name':o.name,'type':b.type if b else None,'shape':b.collision_shape if b else None,
      'hide_viewport':o.hide_viewport,'group':list(b.collision_collections) if b else None,'dimensions':list(o.dimensions),
      'kinematic':b.kinematic if b else None,'world':list(map(list,o.matrix_world))})
world.enabled=True;frame(1);rows=[]
for f in range(1,122):
    frame(f)
    if f%10==1:
        row={'frame':f,'cube_z':cube.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.z,
          'ground_z':ground.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.z,
          'shield_z':proxy.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.z,
          'sabre_z':weapon.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.z}
        rows.append(row);print('## actual physics control',row,flush=True)
(H/'physics_diagnostic.json').write_text(json.dumps({'production_setup':catalog,'control_cube_samples':rows,'scope':'Actual production physics setup plus independent cube outside actor; no candidate repair or certification'},indent=2),encoding='utf-8')
