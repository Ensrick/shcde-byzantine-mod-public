"""Sequential headless export; fail closed, keep every source and log."""
import argparse,json,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
BLOCKS=('draw_level','aim_level','release_level','draw_up','aim_up','release_up','draw_down','aim_down','release_down','alert','relaxed')
def run(cmd,name):
    with (ROOT/(name+'.log')).open('w') as log:
        p=subprocess.run([str(v) for v in cmd],cwd=REPO,stdout=log,stderr=subprocess.STDOUT)
    assert p.returncode==0,(name,p.returncode)
    print(name,'complete',flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--first-block',choices=BLOCKS,default=BLOCKS[0]);ap.add_argument('--patterns',nargs='+',type=int,default=list(range(1,8)));args=ap.parse_args()
    assert len(set(args.patterns))==len(args.patterns) and all(1<=p<=7 for p in args.patterns)
    ROOT.mkdir(parents=True,exist_ok=True)
    # GPU rendering and CPU finishing have separate outputs. Pattern-one raw
    # geometry is complete before another pattern uses it. Finishes are joined
    # and every subprocess result inspected before claiming export complete.
    futures=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for pattern in args.patterns:
            out=ROOT/f'pattern_{pattern}'
            blocks=BLOCKS[BLOCKS.index(args.first_block):] if pattern==1 else BLOCKS
            for block in blocks:
                raw=out/'raw'/block/'frames.json';finished=out/'finished'/block/'frames.json'
                if not raw.exists():
                    run([BLENDER,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',HERE/'render.py','--','--block',block,'--pattern',pattern,'--out',out],f'render_{pattern}_{block}')
                if not finished.exists():
                    futures.append(pool.submit(run,[sys.executable,HERE/'finish.py','--raw',out/'raw','--out',out/'finished','--groups',block],f'finish_{pattern}_{block}'))
                (ROOT/'progress.json').write_text(json.dumps({'pattern':pattern,'block':block,'rendered':True,'time':time.time()})+'\n')
        for future in futures:future.result()
    for pattern in args.patterns:
        for block in BLOCKS:assert (ROOT/f'pattern_{pattern}/finished'/block/'frames.json').exists(),(pattern,block)
    print('EXPORT REQUESTED PATTERNS COMPLETE',args.patterns,flush=True)
if __name__=='__main__':main()
