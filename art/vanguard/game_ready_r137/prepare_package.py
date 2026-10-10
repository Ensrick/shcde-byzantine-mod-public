"""Freeze original-shape R135 plus approved dig inputs without copying renders.

This prepares only nine banks. It explicitly cannot promote the18-bank runtime.
Triangular complete-action banks need their own fit, recipe and package checks.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path

H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--base-plan',type=Path,required=True)
    ap.add_argument('--dig-plan',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();base=read(a.base_plan);dig=read(a.dig_plan)
    assert base['patterns']==dig['patterns']
    assert base['game']==dig['game'] and base['plugin']==dig['plugin']
    assert base['baseline_dll_sha256']==dig['baseline_dll_sha256']
    assert len(base['groups'])==12 and len(dig['groups'])==1
    group=dig['groups'][0]
    assert group['name']=='dig' and group['first']==768 and len(group['samples'])==15
    assert group['appearance_prepared']
    for p in (base,dig):
        for rel,digest in p['script_hashes'].items():assert sha(R/rel)==digest,('provider changed',rel)
        for g in p['groups']:assert sha(g['scene'])==g['sha256'],('source changed',g['name'])
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    result={**base,'output':str(out),'groups':base['groups']+dig['groups'],
            'retained_r135_output':base['output'],'dig_output':dig['output'],
            'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
            'inputPlans':{'base':sha(a.base_plan),'dig':sha(a.dig_plan)},
            'script_hashes':{**base['script_hashes'],**dig['script_hashes'],
                             'art/vanguard/game_ready_r137/pack.py':sha(H/'pack.py')},
            'promotionReady':False,
            'scope':'Nine original-shape paints plus approved120-slot dig. Additional triangular18-bank runtime remains blocked on graphics/review.'}
    (out/'plan.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Prepared13 original-shape action groups; no render/install/triangle completeness inferred',out)

if __name__=='__main__':main()
