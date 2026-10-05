"""Inspect constrained fitting response, separate from animation approval."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=')[0],str(p),'exec'))
r=json.loads((ROOT/'rejected_plane_timing_47.json').read_text());entry=r['entry'];v=np.array(entry['values'])
protract(entry['degrees'])
for i,s in enumerate('lr'):models[s].apply(v[i*7:(i+1)*7])
bpy.context.view_layer.update()
vv,W,cost=solve(sourceHands['r'][0]+np.array([0,-entry['reach'],0]),np.array([0,0,1.]),v,v)
obs=observe(W)
try:guard.structural();equipped_observation(obs);status='PASS'
except MotionRejected as e:status=str(e)
axisError=math.degrees(math.acos(np.clip(W.col[2].z,-1,1)))
out={'source_sha256':SOURCE,'mechanical_subset_status':status,'target_axis_error_deg':axisError,'target_reached':axisError<=5,'complete_probe_success':status=='PASS' and axisError<=5,'axis_world':list(W.col[2].to_3d()),'cost':cost,'native_change_deg':float(np.max(np.abs(vv-v))*180/math.pi),'observation':obs,'scope':'One unsaved static target; not animation approval. Mechanical contact success cannot substitute for reaching the requested target.'}
(ROOT/'solver_response.json').write_text(json.dumps(out,indent=2))
print('## Solver response',status,'target reached',out['target_reached'],'axis error',axisError,'native change',out['native_change_deg'],flush=True)
