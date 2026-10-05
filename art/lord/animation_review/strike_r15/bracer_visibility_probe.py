"""Check whether hidden equipped meshes really follow trial pose changes."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;ac.play(rig,bpy.data.actions['Lord_R15_Analytic_Free_Grip_Endpoint_ONLY']);scene.frame_set(44);bpy.context.view_layer.update();rows={}
for s,prefix in [('L','LORD_R7_'),('R','LORD_R8_R_')]:
 obj=bpy.data.objects['Lord_Varangian_Bracer_'+s];pb=rig.pose.bones[prefix+'Shoulder'];old=pb.matrix_basis.copy();a,_=gk.world_mesh(obj)
 obj.hide_viewport=True;pb.rotation_euler.x+=math.radians(8);bpy.context.view_layer.update();hidden,_=gk.world_mesh(obj)
 obj.hide_viewport=False;bpy.context.view_layer.update();visible,_=gk.world_mesh(obj)
 rows[s]={'hidden_visible_max_vertex_difference_m':float(np.max(np.linalg.norm(hidden-visible,axis=1))),'visible_pose_change_m':float(np.max(np.linalg.norm(a-visible,axis=1)))}
 pb.matrix_basis=old;bpy.context.view_layer.update()
(ROOT/'bracer_visibility_probe.json').write_text(json.dumps(rows,indent=2));print('## Bracer visibility diagnostic',json.dumps(rows),flush=True)
