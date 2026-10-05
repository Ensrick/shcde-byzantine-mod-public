"""Diagnose source/current arm authority before trusting a grip solve."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets_shoulder.json').read_text())
scene.frame_set(0);bpy.context.view_layer.update();W=Matrix(data['frames'][0]['weapon_world_matrix']);result={}
for s,c in data['frames'][0]['arms'].items():
 M=rig.pose.bones['hand_'+s].matrix;source=Matrix(data['source_hand_matrices'][s]);palm=Vector(c['palm_hand_local_m'])
 actual=bindings.forward_height(rig.matrix_world@M@palm);wanted=bindings.forward_height(rig.matrix_world@source@palm)
 width=bindings.height_direction(wanted,rig.matrix_world.to_3x3()@source.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
 shaft=W.col[2].to_3d().normalized()
 result[s]={'source_palm':list(wanted),'current_palm':list(actual),'entry_error_mm':(actual-wanted).length*1000,'source_socket_local':list(W.inverted()@wanted),'current_socket_local':list(W.inverted()@actual),'source_channel_axis':list(width),'source_channel_vs_shaft_deg':math.degrees(width.angle(shaft)),'hand_matrix_error':max(abs(M[i][j]-source[i][j]) for i in range(4) for j in range(4))}
(ROOT/'source_entry_audit.json').write_text(json.dumps({'body_sha256':sha(bpy.data.filepath),'arms':result},indent=2));print('## SOURCE ENTRY AUDIT',json.dumps(result),flush=True)
