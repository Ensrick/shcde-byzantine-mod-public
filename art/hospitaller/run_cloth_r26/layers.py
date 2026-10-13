"""Separate native mantle contacts from its rendered thickness contacts."""
import argparse
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--frozen',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.stage),load_ui=False,use_scripts=False)
    native=bpy.data.objects['R26 | native mantle']
    cloth=next(m for m in native.modifiers if m.type=='CLOTH')
    state={o.name:dict(use=o.collision.use,hidden=o.hide_get(),viewport=o.hide_viewport,
             modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers],
             culling=o.collision.use_culling,normal=o.collision.use_normal,outer=o.collision.thickness_outer)
           for o in cloth.collision_settings.collection.objects}
    descriptions={key:cloth.collision_settings.bl_rna.properties[key].description
                  for key in ('use_collision','distance_min','collection')}
    body=bpy.data.objects['Foot R1 | body']
    descriptions.update({key:body.collision.bl_rna.properties[key].description for key in ('use','use_normal','use_culling')})
    bpy.ops.wm.open_mainfile(filepath=str(args.frozen),load_ui=False,use_scripts=False)
    obj=bpy.data.objects['R26 | frozen native mantle']
    source=bpy.data.objects['Foot R1 | body']
    layers=[]
    modifiers=[dict(name=m.name,type=m.type,thickness=getattr(m,'thickness',None),offset=getattr(m,'offset',None))
               for m in obj.modifiers]
    for phase in (121,186,241):
        frame(phase)
        skin=fit.evaluated(source)
        full=fit.evaluated(obj)
        flags=[mod.show_viewport for mod in obj.modifiers]
        for mod in obj.modifiers:
            mod.show_viewport=False
        fit.update()
        raw=fit.evaluated(obj)
        pairs=fit.crossings(*raw,*skin)
        for mod,enabled in zip(obj.modifiers,flags):
            mod.show_viewport=enabled
        fit.update()
        final=fit.evaluated(obj)
        layers.append(dict(frame=phase,raw_vertices=len(raw[0]),raw_contacts=len(pairs),
                           final_vertices=len(final[0]),final_contacts=len(fit.crossings(*final,*skin))))
    dump(args.out/'layers.json',dict(stage_sha256=sha(args.stage),candidate_sha256=sha(args.frozen),
                                    collider_state=state,descriptions=descriptions,modifiers=modifiers,rows=layers))
    print('R26 LAYER CONTACTS',layers,flush=True)
    print('R26 COLLIDER USE',[(name,r['use']) for name,r in state.items()],flush=True)


if __name__=='__main__':
    main()
