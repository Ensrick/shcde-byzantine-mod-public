"""Keep failed prototype intact; derive a clean-world diagnostic."""
from pathlib import Path
H=Path(__file__).resolve().parent
t=(H/'simulate.py').read_text(encoding='utf-8')
t=t.replace("for o in s.objects:\n if o.rigid_body:","for o in list(s.objects):\n if o.rigid_body:")
t=t.replace("def rb(o,kind,shape):","if s.rigidbody_world:bpy.ops.rigidbody.world_remove()\nbpy.context.view_layer.update()\ndef rb(o,kind,shape):")
t=t.replace("b=rb(proxy,'ACTIVE','CONVEX_HULL');", "bpy.context.view_layer.update()\nb=rb(proxy,'ACTIVE','CONVEX_HULL');")
t=t.replace("for f,val in [(1,True),(2,False)]", "for f,val in [(1,True),(14,True),(15,False)]")
t=t.replace("for fc in anchor.animation_data.action.fcurves:","for f in range(1,15):\n s.frame_set(f);bpy.context.view_layer.update();proxy.matrix_world=bpy.data.objects['Cataphract_Shield'].matrix_world@bpy.data.objects['Cataphract_Shield'].matrix_world.inverted() if False else proxy.matrix_world\nfor fc in anchor.animation_data.action.fcurves:")
t=t.replace("world=s.rigidbody_world;world.substeps_per_frame", "world=s.rigidbody_world;world.enabled=True;world.substeps_per_frame")
t=t.replace("rows=[];mats=[]", "print('## native world enabled',world.enabled,flush=True)\nfor n in colliders:\n v,tri=gk.world_mesh(bpy.data.objects[n]);assert len(v)>0 and len(tri)>0,(n,'empty collider');print('## registered collider',n,len(v),len(tri),flush=True)\nif '--free' in sys.argv:\n bpy.context.view_layer.objects.active=joint;bpy.ops.rigidbody.constraint_remove()\nrows=[];mats=[]")
t=t.replace("round_trial_raw.npz","round_clean_free_raw.npz' if '--free' in sys.argv else 'round_clean_point_raw.npz")
t=t.replace("round_trial_recipe.json","round_clean_free_recipe.json' if '--free' in sys.argv else 'round_clean_point_recipe.json")
(H/'simulate_clean.py').write_text(t,encoding='utf-8')
