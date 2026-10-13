from pathlib import Path
import json,hashlib
import numpy as np
OWN=Path(__file__).resolve().parent
ROOT=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35')
path=ROOT/'native_v6/checkpoint.npz'
before=hashlib.sha256(path.read_bytes()).hexdigest();d=np.load(path);frame=int(d['frame']);positions=d['positions'][-1].copy();after=hashlib.sha256(path.read_bytes()).hexdigest();assert before==after
target=ROOT/'checkpoint_v6_sample.npz';assert not target.exists();np.savez_compressed(target,positions=positions,frame=frame)
text=(OWN/'inspect_input_v6.py').read_text()
text=text.replace("s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update()", "sample=np.load(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/checkpoint_v6_sample.npz'));d=dict(d);d['positions']=sample['positions'];s=bpy.context.scene;s.frame_set(240+int(sample['frame'])%120);bpy.context.view_layer.update()")
text=text.replace("views={'quarter':(3,-4,.1),'side':(-4,0,.1),'rear_quarter':(-3,4,.1),'rear':(0,4,.1)}", "views={'quarter':(3,-4,.1),'rear':(0,4,.1)}")
script=OWN/'inspect_checkpoint_v6.py';assert not script.exists();script.write_text(text)
(ROOT/'checkpoint_v6_sample.json').write_text(json.dumps({'frame':frame,'source_checkpoint_sha256':before,'sample_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'purpose':'Actual intermediate native Cloth diagnosis, no complete action acceptance'},indent=2))
print('Captured native checkpoint',frame,'for two-angle diagnosis')
