"""Fresh evaluated equipment contacts and all original finger controls."""
import argparse,bpy,importlib.util,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r70')
m=types.ModuleType('join_adapter');m.__file__=str(HERE/'render.py')
exec(compile((HERE/'render.py').read_text(encoding='utf-8').replace('m.main()',''),str(HERE/'render.py'),'exec'),m.__dict__)
spec=importlib.util.spec_from_file_location('join_contact_tools',UNIT/'review/axe_chop_r51/r51.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
ap=argparse.ArgumentParser();ap.add_argument('--block',required=True,choices=('chop_to_sweep','sweep_to_chop'))
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
rows=[];leaf={}
# Each source scene opens in a fresh Blender process, so prepared-bow mesh
# caches cannot retain deleted bpy datablocks from a previous scene.
for block in (args.block,):
    approved=m.Equipped(block);sen=approved.sen
    names={b.name for b in sen.rig.data.bones if 'leaf' in b.name}
    for name in names:
        bone=sen.rig.data.bones[name];assert not bone.children,(name,'not terminal')
        weights=[];details=[]
        for ob in bpy.data.objects:
            if ob.type!='MESH':continue
            vg=ob.vertex_groups.get(name)
            if vg:
                values=[g.weight for v in ob.data.vertices for g in v.groups if g.group==vg.index]
                active=not ob.hide_render and any(mod.type=='ARMATURE' and mod.object==sen.rig for mod in ob.modifiers)
                details.append({'object':ob.name,'max_weight':max(values,default=0),'active_current_rig':active})
                if active:weights.extend(values)
        leaf[name]=max(weights,default=0)
        print('LEAF INFLUENCE',name,leaf[name],details,flush=True)
    for p in range(16):
        frame=approved.pose(p,False)
        error=max(abs(frame['pose'].basis()[n][i][j]-mat[i][j]) for n,mat in m.original_fingers.items() for i in range(4) for j in range(4))
        assert error<2e-5,('guard changed original fingers',block,p,error)
    while old.a.v.c.evaluated.__name__=='cached_mesh':old.a.v.c.evaluated=old.a.v.c.evaluated.__globals__['_evaluated']
    selected=old.a.v.c.regions(sen);allowed=old.a.v.seam_permissions(sen);boots=old.a.boots(sen)
    for p in range(16):
        frame=approved.pose(p,False);report=old.r.contacts(sen,frame['pose'],p,selected,allowed,boots)
        report.update(block=block,phase=p);rows.append(report)
        print('R70 join contacts',block,p,report['body_hits'],report['axe'],report['shield'],flush=True)
(ROOT/f'join_audit_{args.block}.json').write_text(json.dumps({'rows':rows,'terminal_leaf_max_weights':leaf,'all_original_fingers_checked':40,
    'coverage':f'{len(rows)} actual equipped guard keys for {args.block}; 32 across both reports. Scoped body/arm, quiver, axe and shield surfaces, soles and wrist/elbow diagnostics. No continuous contact certificate.'},indent=2)+'\n',encoding='utf-8')
