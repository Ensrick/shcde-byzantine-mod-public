"""Sequential headless export; fail closed, keep every source and log."""
import json,subprocess,sys,time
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
    ROOT.mkdir(parents=True,exist_ok=True)
    for pattern in range(1,8):
        out=ROOT/f'pattern_{pattern}'
        for block in BLOCKS:
            raw=out/'raw'/block/'frames.json';finished=out/'finished'/block/'frames.json'
            if not raw.exists():
                run([BLENDER,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',HERE/'render.py','--','--block',block,'--pattern',pattern,'--out',out],f'render_{pattern}_{block}')
            if not finished.exists():
                run([sys.executable,HERE/'finish.py','--raw',out/'raw','--out',out/'finished','--groups',block],f'finish_{pattern}_{block}')
            (ROOT/'progress.json').write_text(json.dumps({'pattern':pattern,'block':block,'finished':True,'time':time.time()})+'\n')
    print('EXPORT COMPLETE',flush=True)
if __name__=='__main__':main()
