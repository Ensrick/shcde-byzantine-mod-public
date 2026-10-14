"""Sparse native-versus-display attribution on an exact completed cloth bank."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import dump,fit,frame,self_pairs,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--bank',type=Path,required=True)
    parser.add_argument('--role',choices=('mantle','cloak'),required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--frames',type=int,nargs='+',default=[1,61,121,161,241,361,391,421,451,481])
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert not args.out.exists()
    bank=np.load(args.bank)['local']
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    original=bpy.data.objects['R26 | native '+args.role]
    cloth=next(m for m in original.modifiers if m.type=='CLOTH')
    assert cloth.point_cache.is_baked
    assert bank.shape==(481,len(original.data.vertices),3)
    fixtures=list(cloth.collision_settings.collection.objects)
    pin=original.vertex_groups[cloth.settings.vertex_group_mass].index
    hard={v.index for v in original.data.vertices if any(g.group==pin and g.weight>=.999 for g in v.groups)}
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport=mod.show_render=False
    obj=original.copy()
    obj.data=original.data.copy()
    bpy.context.scene.collection.objects.link(obj)
    if obj.data.shape_keys:
        obj.shape_key_clear()
    for mod in list(obj.modifiers):
        if mod.type in ('CLOTH','COLLISION'):
            obj.modifiers.remove(mod)
    modifiers=[dict(name=m.name,type=m.type,thickness=getattr(m,'thickness',None),offset=getattr(m,'offset',None)) for m in obj.modifiers]
    rows=[]
    for phase in args.frames:
        frame(phase)
        obj.data.vertices.foreach_set('co',bank[phase-1].ravel())
        obj.data.update()
        row=dict(phase=phase,stages={})
        for stage in ('native','display'):
            for mod in obj.modifiers:
                mod.show_viewport=mod.show_render=stage=='display' and mod.type!='SMOOTH'
            fit.update()
            actual=fit.evaluated(obj)
            intersections={o.name:fit.crossings(*actual,*fit.evaluated(o)) for o in fixtures}
            details={name:[dict(cloth_face=a,target_face=b,cloth_ids=list(actual[1][a]),
                       hard_corners=sum(i in hard for i in actual[1][a])) for a,b in hits[:20]]
                     for name,hits in intersections.items() if hits}
            row['stages'][stage]=dict(self_pairs=len(self_pairs(*actual)),
                contacts={name:len(hits) for name,hits in intersections.items()},examples=details)
        rows.append(row)
        print('R26 GARMENT STAGES',args.role,phase,{stage:dict(self_pairs=value['self_pairs'],
              contacts={name:n for name,n in value['contacts'].items() if n}) for stage,value in row['stages'].items()},flush=True)
    dump(args.out,dict(source_sha256=sha(args.source),bank_sha256=sha(args.bank),role=args.role,
         modifiers=modifiers,rows=rows,boundary='Sparse display attribution only; no native solve or final appearance acceptance'))


if __name__=='__main__':
    main()
