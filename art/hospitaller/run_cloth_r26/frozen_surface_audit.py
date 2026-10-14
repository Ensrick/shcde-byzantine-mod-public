"""Complete integer/half playback contacts on actual final display surfaces."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import bounds_disjoint,components,dump,fit,frame,self_pairs,sha,surface_defects


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    report=json.loads(args.source.with_name('bake.json').read_text())
    check_step=report.get('output_sample_step',1.)*.5
    assert check_step in (.5,.25)
    assert report['candidate_sha256']==sha(args.source)
    assert not args.out.exists()
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    live=[(o.name,m.name) for o in bpy.context.scene.objects for m in o.modifiers
          if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
    assert not live,live
    garments={g['role']:bpy.data.objects[g['display']] for g in report['garments']}
    assert set(garments)=={'mantle','cloak'}
    fixture_collection=bpy.data.collections['R26 | actual equipped native contacts']
    fixtures=[o for o in fixture_collection.objects if not any(w in o.name.lower() for w in ('cloak','mantle'))]
    assert len(fixtures)==17
    # Inspect visible equipment, not a hidden proxy whose geometry may evaluate
    # differently. The separate input-copy gate proves collision following.
    sources=[]
    for fixture in fixtures:
        name=fixture.name.removeprefix('R26 | actual contact ')
        assert name in bpy.data.objects,name
        target=bpy.data.objects[name]
        target.hide_viewport=False
        target.hide_set(False)
        sources.append(target)
    for obj in garments.values():
        assert not obj.hide_render and not obj.hide_viewport and not obj.hide_get()
    rows=[]
    failures=[]
    for phase in np.arange(1.,241.001,check_step):
        frame(float(phase))
        actual={role:fit.evaluated(obj) for role,obj in garments.items()}
        targets={obj.name:fit.evaluated(obj) for obj in sources}
        rejected={role:{name:bounds_disjoint(surface[0],mesh[0]) for name,mesh in targets.items()}
                  for role,surface in actual.items()}
        parts={name:[] if all(rejected[role][name] for role in actual) else components(*surface)
               for name,surface in targets.items()}
        row=dict(phase=float(phase),garments={},layer_pairs=len(fit.crossings(*actual['cloak'],*actual['mantle'])))
        for role,surface in actual.items():
            self_contacts=self_pairs(*surface)
            body_gear={name:0 if rejected[role][name] else len(fit.crossings(*surface,*mesh))
                       for name,mesh in targets.items()}
            actual_parts={name:[] if rejected[role][name] else component for name,component in parts.items()}
            defects=surface_defects(*surface,sources,parts=actual_parts)
            failed=bool(self_contacts or any(body_gear.values()) or defects['zero_edges'] or
                        defects['degenerate_triangles'] or any(defects['contained_vertices'].values()) or
                        defects['ambiguous_containment'])
            row['garments'][role]=dict(self_pairs=len(self_contacts),body_gear=body_gear,
                disjoint_actual_bounds=sorted(name for name,value in rejected[role].items() if value),**defects)
            if failed:
                failures.append(dict(phase=float(phase),role=role,**row['garments'][role]))
        if row['layer_pairs']:
            failures.append(dict(phase=float(phase),role='mantle/cloak',layer_pairs=row['layer_pairs']))
        rows.append(row)
        if int(phase)==phase and int(phase)%30==0:
            print('R26 FROZEN ACTUAL SURFACES',phase,len(failures),flush=True)
    result=dict(candidate_sha256=sha(args.source),status='PASS actual frozen surfaces' if not failures else 'FAIL actual frozen surfaces',
        checked_phases=len(rows),check_step=check_step,live_physics=live,fixture_names=[o.name for o in sources],
        rows=rows,failures=failures,protected_source_unmodified=True,
        boundary='Exact final displayed surfaces at the stated full playback grid; intermediate poses interpolate frozen native samples. '
                 'Disjoint self checks exclude shared vertices. Body is not certified watertight. '
                 'No sub-grid continuous collision or appearance/loop/author acceptance claim.')
    dump(args.out,result)
    assert not failures,(len(failures),'Complete actual frozen surface QA failed; receipt retained')
    print('R26 FROZEN ACTUAL SURFACES PASS',len(rows),flush=True)


if __name__=='__main__':
    main()
