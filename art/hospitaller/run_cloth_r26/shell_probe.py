"""Read actual final-thickness contacts without saving or fitting native output."""
import argparse
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    obj=bpy.data.objects['R26 | frozen native mantle']
    mod=next(m for m in obj.modifiers if m.type=='SOLIDIFY')
    rows=[]
    for phase in (121,126,141,159,186,211,241):
        frame(phase)
        body=fit.evaluated(bpy.data.objects['Foot R1 | body'])
        for thickness in (.003,.006,.012):
            for offset in (-1.,0.,1.):
                mod.thickness,mod.offset=thickness,offset
                fit.update()
                cloth=fit.evaluated(obj)
                rows.append(dict(frame=phase,thickness=thickness,offset=offset,
                                 actual_body_contacts=len(fit.crossings(*cloth,*body))))
    dump(args.out/'shell.json',dict(source_sha256=sha(args.source),rows=rows,
         saved_scene=False,postprojection=False,scope='Thickness-recipe diagnostic only; native samples unchanged'))
    print('R26 ACTUAL SHELL CONTACTS',rows,flush=True)


if __name__=='__main__':
    main()
