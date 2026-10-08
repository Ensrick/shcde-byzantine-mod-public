"""Recheck R76 recipe at every dense tilted-shot pose with actual equipped skin."""
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2];ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r77')
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
def main():
    for block in ('draw_up','release_up','draw_down','release_down'):
        for kind,name in (('audit','contact'),('inspect','inspection')):
            out=ROOT/'source_audit'/block;out.mkdir(parents=True,exist_ok=True)
            if (out/(block+'_'+name+'.json')).exists():continue
            script=HERE.parent/'review/chained_shots_r76'/(kind+'.py')
            with (ROOT/(kind+'_'+block+'.log')).open('w') as log:
                p=subprocess.run([str(BLENDER),'--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(script),'--','--block',block,'--out',str(out)],cwd=REPO,stdout=log,stderr=subprocess.STDOUT)
            assert p.returncode==0,(block,kind,p.returncode)
            print(block,kind,'complete',flush=True)
if __name__=='__main__':main()
