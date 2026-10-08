"""Actual equipped boot geometry and contact order, not an ankle-only certificate."""
import runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
code=runpy.run_path(str(HERE/'render.py'),run_name='r75_recipe')['code']
replacement=r'''
approved=Equipped('release_level');s=approved.sen
v=m.mod('r75_skin_reference',UNIT/'review/direct_up_r31/audit.py').v
while v.c.evaluated.__name__=='cached_mesh':v.c.evaluated=v.c.evaluated.__globals__['_evaluated']
records=[]
for p in range(45,69):
    f=approved.pose(p,False);s.tt.rotation_euler.z=0;bpy.context.view_layer.update()
    feet={side:list(f['pose'].head('foot_'+side)) for side in 'lr'}
    soles={side:[] for side in 'lr'}
    for obj in s.body:
        if not obj.vertex_groups:continue
        co,tr,weights=v.c.evaluated(s,obj.name)
        for side in 'lr':
            ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_'+side,'ball_'+side))>.85]
            soles[side].extend((s.H@co[i]).z for i in ids)
    assert all(len(sole)>20 for sole in soles.values()),'empty actual boot selection'
    records.append({'phase':p,'feet':feet,'rotations':{n:list(f['pose'].m[n].to_quaternion()) for n in ('pelvis','foot_l','foot_r')},'sole_min_z_m':{k:min(v) for k,v in soles.items()},'sole_vertices':{k:len(v) for k,v in soles.items()}})
out=Path(args[args.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
(out/'actual_boot_contacts.json').write_text(json.dumps({'records':records,'scope':'Weighted boot skin, all 24 post-release poses; not dynamic balance or continuous collision.'},indent=2)+'\n')
print('BOOT AUDIT',min(r['sole_min_z_m'][k] for r in records for k in 'lr'),flush=True)
'''
assert code.count('m.main()')==1
exec(compile(code.replace('m.main()',replacement),str(HERE/'render.py'),'exec'),{'__file__':str(HERE/'render.py'),'__name__':'__main__'})
