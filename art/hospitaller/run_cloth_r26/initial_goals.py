"""Read-only exact sewn cloak input-goal check against its actual body and gear."""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feedback import check_goals,dump,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    recipe=json.loads(args.source.with_name('prepare.json').read_text())
    assert sha(args.source)==recipe['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    obj=bpy.data.objects['R26 | native cloak']
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    fixtures=[o for o in cloth.collision_settings.collection.objects if o.name!='R26 | native mantle']
    assert len(fixtures)==17
    reports=[]
    for index,fixture in enumerate(fixtures):
        output=args.out/f'fixture_{index:02d}.json'
        check_goals(obj,fixture,fixture.name,output)
        reports.append(dict(object=fixture.name,receipt_sha256=sha(output)))
    dump(args.out/'preflight.json',dict(status='PASS',source_sha256=sha(args.source),fixtures=reports,
         boundary='Integer exact native input targets; not simulated cloth/appearance approval'))


if __name__=='__main__':
    main()
