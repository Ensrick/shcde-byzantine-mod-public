"""Sequential owned headless render/finish; raw subprocess logs remain external."""
import argparse,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
ROOT=Path('D:/CodexArtReviews/sentinel_hip_foot_recovery_r75')
def run(command,name):
 with (ROOT/(name+'.log')).open('w') as log:
  p=subprocess.run([str(s) for s in command],cwd=REPO,stdout=log,stderr=subprocess.STDOUT)
 assert p.returncode==0,(name,p.returncode)
 print(name,'completed',flush=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('blocks',nargs='+');args=ap.parse_args()
 for block in args.blocks:
  out=ROOT/'final/pattern_1'
  assert not (out/'raw'/block/'frames.json').exists(),'Preserve prior render'
  run([BLENDER,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',HERE/'render.py','--','--block',block,'--pattern','1','--out',out],'render_'+block)
  run([sys.executable,REPO/'art/hoplite/sprites/finish_sprites.py','--raw',out/'raw','--out',out/'finished','--groups',block],'finish_'+block)
if __name__=='__main__':main()
