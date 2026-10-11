"""Check freeze attachment coordinates without enabling any live physics."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    record=json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source)==record['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    assert not [(o.name,m.name) for o in bpy.context.scene.objects for m in o.modifiers
        if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
    body=bpy.data.objects['Foot R1 | body']
    body.hide_viewport=False
    body.hide_set(False)
    rows=[]
    for garment in record['garments']:
        live=bpy.data.objects[garment['object']]
        frozen=bpy.data.objects[garment['display']]
        for obj in (live,frozen):
            obj.hide_viewport=False
            obj.hide_set(False)
        actual_modifiers=[dict(name=m.name,type=m.type,enabled=m.show_viewport)
            for m in frozen.modifiers]
        for obj in (live,frozen):
            for m in obj.modifiers:
                m.show_viewport=False
        matrices=[]
        for f in (1,121,161,221,241,261,281,301):
            frame(f)
            error=float(np.max(np.abs(np.array(live.matrix_world)-np.array(frozen.matrix_world))))
            matrices.append(dict(frame=f,maximum_world_matrix_error=error))
        frame(1)
        raw_frozen=fit.evaluated(frozen)
        raw_initial=fit.evaluated(live)
        assert len(raw_frozen[0])==len(raw_initial[0])
        initial_error=max((a-b).length for a,b in zip(raw_frozen[0],raw_initial[0]))
        surfaces={name:fit.evaluated(bpy.data.objects[name]) for name in record['colliders']}
        rows.append(dict(role=garment['role'],matrix_samples=matrices,
            maximum_initial_world_vertex_error=initial_error,display_modifiers=actual_modifiers,
            initial_body_crossings=len(fit.crossings(*raw_frozen,*fit.evaluated(body))),
            initial_collider_crossings={name:len(fit.crossings(*raw_initial,*mesh)) for name,mesh in surfaces.items()}))
        assert max(x['maximum_world_matrix_error'] for x in matrices)<2e-6
        assert initial_error<1e-5
    dump(a.out,dict(candidate_sha256=sha(a.source),rows=rows,live_physics=False,
        scope='Frozen/native attachment equivalence and initial rest contacts; no live cache opened or cloth rebaked.'))
    print('FREEZE WORLD ATTACHMENT VERIFIED',rows,flush=True)


if __name__=='__main__':
    main()
