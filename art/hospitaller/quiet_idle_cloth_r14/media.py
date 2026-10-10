"""Reuse checked native compositor with explicit, unique media-label substitutions."""
import argparse
import json
import shutil
import sys
from pathlib import Path


def substitute(code, before, after, count):
    assert code.count(before) == count, (before, code.count(before), count)
    return code.replace(before, after)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--publish', type=Path, required=True)
    p.add_argument('--kind', choices=['Quiet_Idle','Inspection_Cloth'], required=True)
    a = p.parse_args()
    here = Path(__file__).resolve().parent
    source = here.parent/'sword_inspection_idle_r12/compose_idle.py'
    code = source.read_text()
    label = 'Quiet idle' if a.kind == 'Quiet_Idle' else 'Sword inspection | cloth correction'
    code = substitute(code,'Slow sword inspection | ',label+' | ',1)
    code = substitute(code,'Matching cloak/mantle ON and OFF | front and right | full raise/look/lower',
        'Matching cloak/mantle ON and OFF | front and right | '+label,1)
    code = substitute(code,'Crusader_Sword_Inspection_R12_',f'Crusader_{a.kind}_R14_',3)
    # Only labels/filenames differ. Native pixels, masks, alpha, helmet and timing
    # checks run through the same source compositor; no animation transforms.
    namespace = dict(__file__=str(source),__name__='r14_scoped_compositor')
    exec(compile(code,str(source),'exec'),namespace)
    sys.argv = [str(source),'--raw',str(a.raw),'--out',str(a.out),'--publish',str(a.publish)]
    namespace['main']()
    compact_source = here.parent/'sword_inspection_wrist_r13/compact.py'
    compact_code = compact_source.read_text()
    compact_code = substitute(compact_code,'from record import sha','# sha supplied by the native compositor namespace',1)
    compact_code = substitute(compact_code,'Crusader_Sword_Inspection_R13_',f'Crusader_{a.kind}_R14_',2)
    compact_code = substitute(compact_code,'inward wrist inspection R13',label+' R14',1)
    compact_namespace = dict(__file__=str(compact_source),__name__='r14_compact',sha=namespace['sha'])
    exec(compile(compact_code,str(compact_source),'exec'),compact_namespace)
    compact_namespace['sha'] = namespace['sha']
    sys.argv = [str(compact_source),'--media',str(a.out),'--publish',str(a.publish)]
    compact_namespace['main']()
    report = json.loads((a.out/'media.json').read_text())
    report['kind'] = a.kind
    report['label_only_adapter'] = True
    (a.out/'media.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
