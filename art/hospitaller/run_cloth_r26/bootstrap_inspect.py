"""Read-only attribution of a rejected native cloak's added surface contacts."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import self_pairs,dump,fit,frame,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--bank',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--frames',type=int,nargs='+',default=[85,86,87,121,161,241,361,369,391,427,481])
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert not args.out.exists()
    bank=np.load(args.bank)['local']
    assert bank.shape==(481,1353,3)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    original=bpy.data.objects['R26 | native cloak']
    obj=original.copy()
    obj.data=original.data.copy()
    bpy.context.scene.collection.objects.link(obj)
    obj.shape_key_clear()
    for mod in list(obj.modifiers):
        if mod.type in ('CLOTH','COLLISION'):
            obj.modifiers.remove(mod)
    subdiv=next(m for m in obj.modifiers if m.type=='SUBSURF')
    shell=next((m for m in obj.modifiers if m.type=='SOLIDIFY'),None)
    if shell is None:
        shell=obj.modifiers.new('Diagnostic extrusion only','SOLIDIFY')
    settings={name:getattr(shell,name) for name in ('thickness','offset','use_even_offset',
                'thickness_clamp','use_thickness_angle_clamp','solidify_mode')}
    print('R26 SOURCE SHELL',settings,flush=True)
    rows=[]
    body=bpy.data.objects['R26 | cloak-specific actual body contact']
    for phase in args.frames:
        frame(phase)
        obj.data.vertices.foreach_set('co',bank[phase-1].ravel())
        obj.data.update()
        for mod in obj.modifiers:
            mod.show_viewport=mod.show_render=False
        counts={}
        samples={}
        body_counts={}
        kind=subdiv.subdivision_type
        for stage,thickness,offset in (('native',None,None),('subdiv',0,0),
            ('shell8_inward',.008,-1),('shell8_outward',.008,1),
            ('shell4_inward',.004,-1),('shell4_outward',.004,1),('shell15_centered',.0015,0),
            ('shell15_simple',.0015,0),('shell15_clamp',.0015,0),('simple_subdiv',0,0)):
            subdiv.show_viewport=stage!='native'
            subdiv.subdivision_type='SIMPLE' if stage=='simple_subdiv' else kind
            shell.show_viewport=stage not in ('native','subdiv','simple_subdiv')
            if shell.show_viewport:
                shell.thickness=thickness
                shell.offset=offset
                shell.use_even_offset=False if stage=='shell15_simple' else settings['use_even_offset']
                shell.thickness_clamp=.5 if stage=='shell15_clamp' else settings['thickness_clamp']
                shell.use_thickness_angle_clamp=stage=='shell15_clamp' or settings['use_thickness_angle_clamp']
            fit.update()
            actual=fit.evaluated(obj)
            pairs=self_pairs(*actual)
            counts[stage]=len(pairs)
            samples[stage]=pairs[:12]
            body_counts[stage]=len(fit.crossings(*actual,*fit.evaluated(body)))
        subdiv.subdivision_type=kind
        rows.append(dict(phase=phase,pairs=counts,examples=samples,body_pairs=body_counts))
        print('R26 BOOTSTRAP SURFACES',phase,counts,body_counts,flush=True)
    dump(args.out,dict(source_sha256=sha(args.source),bank_sha256=sha(args.bank),rows=rows,source_shell=settings,
         boundary='Sparse native/surface attribution only; modifiers changed in disposable unsaved diagnostic'))


if __name__=='__main__':
    main()
