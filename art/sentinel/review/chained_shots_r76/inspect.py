"""Actual boot support, arrow alignment and native ready-to-ready seams."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
code=runpy.run_path(str(HERE/'render.py'),run_name='r76_recipe')['code']
replacement=r'''
approved=Equipped(args[args.index('--block')+1]);s=approved.sen
v=m.mod('r76_inspection_reference',UNIT/'review/direct_up_r31/audit.py').v
while v.c.evaluated.__name__=='cached_mesh':v.c.evaluated=v.c.evaluated.__globals__['_evaluated']
records=[]
for p in range(len(approved.sample_times)):
    f=approved.pose(p,False);s.tt.rotation_euler.z=0;bpy.context.view_layer.update()
    soles={side:[] for side in 'lr'}
    for obj in s.body:
        if not obj.vertex_groups:continue
        co,tr,weights=v.c.evaluated(s,obj.name)
        for side in 'lr':
            ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_'+side,'ball_'+side))>.85]
            soles[side].extend((s.H@co[i]).z for i in ids)
    assert all(len(a)>20 for a in soles.values()),'Empty boot selection'
    arrow=None
    if f['arrow'] is not None:
        origin=f['arrow'].translation;axis=f['arrow'].to_3x3().col[2].normalized()
        hand=(f['pose'].m['hand_r']@s.sock_r).translation;goal=f['bow']@s.arrow_pass
        arrow={'palm_to_shaft_axis_m':(hand-origin).cross(axis).length,
               'bow_pass_to_shaft_axis_m':(goal-origin).cross(axis).length,
               'basis_scale_error':max(abs(q-1.) for q in f['arrow'].to_scale()),
               'source_phase':f['source_phase']}
    records.append({'phase':p,'source_s':approved.sample_times[p],
        'feet':{side:list(f['pose'].head('foot_'+side)) for side in 'lr'},
        'foot_quaternions':{side:list(f['pose'].m['foot_'+side].to_quaternion()) for side in 'lr'},
        'pelvis':list(f['pose'].m['pelvis'].to_quaternion()),
        'bow_grip_z_m':f['bow'].translation.z,'sole_min_z_m':{k:min(a) for k,a in soles.items()},
        'sole_vertices':{k:len(a) for k,a in soles.items()},'arrow':arrow})
out=Path(args[args.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
(out/(approved.block+'_inspection.json')).write_text(json.dumps({'block':approved.block,'records':records,'scope':'Actual boot skin and prop transforms at all native preview poses. Not continuous collision or dynamic balance.'},indent=2)+'\n')
print('R76 INSPECT',approved.block,len(records),min(r['sole_min_z_m'][s] for r in records for s in 'lr'),flush=True)
'''
assert code.count('m.main()')==1
exec(compile(code.replace('m.main()',replacement),str(HERE/'render.py'),'exec'),{'__file__':str(HERE/'render.py'),'__name__':'__main__'})
