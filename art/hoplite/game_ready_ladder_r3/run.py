"""Headless, bounded render/finish queue. No game or desktop interaction."""
from pathlib import Path
import subprocess,sys,json
from concurrent.futures import ThreadPoolExecutor,as_completed
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
frozen=json.loads((HERE/'inputs.json').read_text())
def render(pair):
    pattern,beard=pair;folder=HERE/'out'/pattern/beard;folder.mkdir(parents=True,exist_ok=True)
    cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2',
        '--python-exit-code','1','--python',str(HERE/'render.py'),'--','--pattern',pattern,'--beard',beard,'--blocks','ladder_private']
    with (folder/'render.log').open('w') as log:
        result=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    assert result.returncode==0,(pattern,beard,'render failed: see render.log')
    print('RENDERED',pattern,beard,flush=True)
    return pair
def pack(pair):
    pattern,beard=pair;folder=HERE/'out'/pattern/beard
    with (folder/'pack.log').open('w') as log:
        result=subprocess.run([sys.executable,str(HERE/'pack.py'),'--pattern',pattern,'--beard',beard],
            cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    assert result.returncode==0,(pattern,beard,'pack failed: see pack.log')
    print('FINISHED',pattern,beard,flush=True)
canonical=[('scalloped_star',b) for b in frozen['beards']]
others=[(p,b) for p in frozen['patterns'] if p!='scalloped_star' for b in frozen['beards']]
if '--pack-only' not in sys.argv:
    with ThreadPoolExecutor(3) as pool:
        for future in as_completed([pool.submit(render,p) for p in canonical]):future.result()
        for future in as_completed([pool.submit(render,p) for p in others]):future.result()
# Each silhouette is cached by the original finisher; cache is shared losslessly.
for pair in canonical+others:pack(pair)
unit=HERE/'out/package/units/Hoplite';src=unit/'variants/plain_clean/body_pikeman_ladder'
shutil=__import__('shutil');shutil.copytree(src,unit/'body_pikeman_ladder')
print('ALL 14 APPEARANCES AND DEFAULT PACKED',flush=True)
