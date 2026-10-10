import bpy,json,sys,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
bpy.ops.wm.open_mainfile(filepath=str(H.parent/'dig_tgrip_amplitude_r45/out/hoplite_tgrip_motion.blend'));sc=bpy.context.scene;tool=bpy.data.objects['B3_Shovel'];vs=np.array([list(v.co) for v in tool.data.vertices]);rows=[]
for z in (.02,.3,.5,.7,.87,.92,.97,1.02,1.07):
 a=vs[abs(vs[:,2]-z)<.03];center=a[abs(a[:,0])<.035];edge=a[abs(a[:,0])>.08];row={'z':z,'n':len(a),'center':center.mean(axis=0).tolist() if len(center) else None,'edge':edge.mean(axis=0).tolist() if len(edge) else None};rows.append(row)
print(json.dumps(rows));report={'local_slices':rows,'range':[[float(vs[:,i].min()),float(vs[:,i].max())] for i in range(3)],'material_names':[m.name for m in tool.data.materials],'lift_y_world_z':None};sc.frame_set(193);report['lift_y_world_z']=tool.matrix_world.to_3x3().col[1].z;(H/'out/prop_orientation_before.json').write_text(json.dumps(report,indent=2)+'\n');print('PROP_REPORT',json.dumps(report))
