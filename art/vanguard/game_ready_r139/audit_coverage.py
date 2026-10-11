"""Read actual failed atlases. Reject silent legacy fill for required actions.

This is an asset/compiled-route audit, not a game test or author acceptance.
No files in the game install are written. Report absent normal and alternate
coverage separately, because SetBodySpriteHook prefers Alternate when requested.
"""
import argparse,csv,hashlib,json
from pathlib import Path

ACTION_RANGES={
    'walk_javelin':(0,127), 'walk_sword':(128,255),
    'run_javelin':(256,383), 'run_sword':(384,511),
    'melee':(512,767), 'dig_fill':(768,887), 'climb':(888,983),
    'native_javelin_idle':(984,1239), 'native_sword_idle':(1240,1495),
    'throw':(1496,1751), 'arrow_death':(1752,1943),
    'backward_death':(1944,2135), 'forward_death':(2172,2363),
}

def keys(path):
    with (path/'frames.tsv').open(encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    result={(int(r['slot']),int(r['alt'])) for r in rows}
    assert len(rows)==len(result),f'duplicate native keys: {path}'
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--captured',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--require-complete',action='store_true')
    a=ap.parse_args();root=a.captured/'BepInEx/plugins/ByzantineUnits/units/Vanguard'
    base=root/'body_skirmisher';original=keys(base)
    banks=sorted((root/'shields').rglob('body_skirmisher/frames.tsv'))
    assert len(banks)==18,len(banks)
    result=[];missing=0
    for tsv in banks:
        current=keys(tsv.parent);actions={}
        for name,(lo,hi) in ACTION_RANGES.items():
            expected={k for k in original if lo<=k[0]<=hi}
            gap=expected-current;missing+=len(gap)
            actions[name]={'baseNormal':sum(k[1]==0 for k in expected),
                           'baseAlternate':sum(k[1]==1 for k in expected),
                           'currentNormal':sum(k[1]==0 for k in expected&current),
                           'currentAlternate':sum(k[1]==1 for k in expected&current),
                           'legacyNormal':sum(k[1]==0 for k in gap),
                           'legacyAlternate':sum(k[1]==1 for k in gap)}
        result.append({'bank':tsv.parent.relative_to(root).as_posix(),
                       'framesSHA256':hashlib.sha256(tsv.read_bytes()).hexdigest(),
                       'actions':actions})
    record={'schema':'vanguard-r139-actual-coverage/1',
            'baseline':'installed R138 / Units0.1.66',
            'passed':missing==0,'missingRequiredAcross18':missing,
            'scope':'Actual atlas keys before installed loader legacy fill; native alternate requests use installed SetBodySpriteHook precedence. Native idle rows may be remapped to private current idles; traced separately.',
            'banks':result}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    for name,row in result[0]['actions'].items():
        print(name,': current normal/alternate',row['currentNormal'],row['currentAlternate'],
              '; legacy normal/alternate',row['legacyNormal'],row['legacyAlternate'])
    print('COMPLETE CURRENT APPEARANCE:', 'PASS' if missing==0 else f'REJECT {missing} legacy keys across18 banks')
    if a.require_complete and missing:raise SystemExit(2)

if __name__=='__main__':main()
