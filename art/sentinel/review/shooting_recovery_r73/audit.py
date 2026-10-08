"""Audit every candidate pose with fresh equipped mesh contact reads."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
code=(HERE/'render.py').read_text()
assert code.count('m.main()')==1
code=code.replace('m.main()',r'''
approved=Equipped(args[args.index('--block')+1]);s=approved.sen
audit=m.mod('r73_contact_reference',UNIT/'review/direct_up_r31/audit.py');v=audit.v
while v.c.evaluated.__name__=='cached_mesh':v.c.evaluated=v.c.evaluated.__globals__['_evaluated']
selection=v.c.regions(s);allowed=v.seam_permissions(s);records=[]
for p in range(len(approved.sample_times)):
    f=approved.pose(p,False);s.tt.rotation_euler.z=0;bpy.context.view_layer.update()
    contacts,_=v.check(s,selection,allowed)
    mechanical=s.flex.apply(f)
    records.append({'phase':p,'source_s':approved.sample_times[p],
        'arm_surface_pairs':sum(sum(x['surface_pairs'].values()) for x in contacts.values()),
        'contained_arm_points':sum(sum(x['contained_points'].values()) for x in contacts.values()),
        'selected_vertices':{side:selection[side] if isinstance(selection[side],int) else str(type(selection[side])) for side in selection},
        'contacts':contacts,'joints':v.joint_report(s,f['pose']),'bow':mechanical,
        'feet':{side:list(f['pose'].head('foot_'+side)) for side in 'lr'}})
    if p%12==0:print('R73 CONTACT',p,records[-1]['arm_surface_pairs'],records[-1]['contained_arm_points'],flush=True)
result={'block':approved.block,'style':style,'source_sha256':approved.source_sha,
    'samples':len(records),'records':records,'source_unchanged':m.sha(approved.source)==approved.source_sha,
    'coverage':'Actual equipped arm-to-body mesh reads and joint reports at every exported 40 Hz pose; existing seam exclusions. Not continuous collision, measured bow loads, balance or live acceptance.'}
assert result['source_unchanged']
out=Path(args[args.index('--out')+1]);(out/(approved.block+'_contact.json')).write_text(json.dumps(result,indent=1,default=str)+'\n')
print('R73 AUDIT COMPLETE',approved.block,len(records),flush=True)
''')
exec(compile(code,str(HERE/'render.py'),'exec'),{'__file__':str(HERE/'render.py'),'__name__':'__main__'})
