from pathlib import Path
import bpy,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_K.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;ob=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in ob.modifiers if m.type=='CLOTH')
report={'scene_gravity':list(s.gravity),'use_gravity':s.use_gravity,'unit_scale':s.unit_settings.scale_length,'unit_system':s.unit_settings.system,
        'fps':s.render.fps,'fps_base':s.render.fps_base,'simulation_start':m.point_cache.frame_start,
        'cloth_local_gravity':list(m.settings.gravity),'wind':m.settings.effector_weights.wind,'gravity_weight':m.settings.effector_weights.gravity,
        'cape_object_world':c.matrix(ob.matrix_world),'steps':[]}
for f in range(1,6):
    s.frame_set(f);bpy.context.view_layer.update();gk.world_mesh(ob)
    result=m.solver_result
    report['steps'].append({'frame':f,'status':list(result.status) if result else None,'error':result.max_error if result else None,'iterations':result.max_iterations if result else None})
(H/'scene_physics_K_audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('## R109 actual scene physics inputs',report,flush=True)
