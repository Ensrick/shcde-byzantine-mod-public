"""Read-only pinned source and validated native helper access."""
from pathlib import Path
import sys,json,importlib.util
import bpy,numpy as np
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r108')
O.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(H.parent/'design_r99'))
import motion as a
LANCE='Mameluke_Arabic_Lance_R42'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def receipt(folder,name='scene_receipt.json'):
    return json.loads((H.parent/folder/name).read_text(encoding='utf-8'))
SOURCES={k:receipt(f) for k,f in [('scale','design_r101'),('lamellar','design_r103'),('relaxed','design_r104'),('attentive','design_r105'),('look','design_r107')]}
SOURCES['lance_relaxed']=receipt('design_r74','AUTHOR_APPROVAL_2026-10-09.json')['approved']['lance']
SOURCES['lance_attentive']=receipt('design_r77','AUTHOR_APPROVAL_2026-10-10.json')
def opened(key):
    z=SOURCES[key];assert a.g.sha(z['scene'])==z['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);a.frame(1)
    return z
def matrix(m):return np.array(m).tolist()
def write(name,x):(H/name).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
