"""Apply native TRS precision correction without repeating the arm search."""
import importlib.util,json
from pathlib import Path
HERE=Path(__file__).parent
sp=importlib.util.spec_from_file_location('r22_native_precision_motion',HERE/'motion.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
c=m.c;sen=c.setup();m.flex_setup(sen);fs=m.frames(sen)
report=m.canonicalize(sen,fs)
c.write('frames.json',{'source':'../border_shot_r20/frames.json','frames':[{k:c.shot.plain(v) for k,v in f.items() if k!='pose'} for f in fs]})
mechanics=json.loads((HERE/'mechanics.json').read_text());mechanics['frames']=report;mechanics['native_precision']='Local matrices decomposed/recomposed as native TRS keys; dependent palm mounts and nock carried coherently. Initial foot/toe maximum matrix-component discrepancy 2.0325e-5 rejected at unchanged 2e-5 gate.'
c.write('mechanics.json',mechanics)
print('## R22 native TRS precision correction',flush=True)
