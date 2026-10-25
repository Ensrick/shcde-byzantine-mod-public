"""Same complete equipped checks with preserved original cloth-key prefix."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common
old=Path.read_text
def read(p,*args,**kwargs):
    if p==common.S/'manifest.json':return old(common.S/'manifest_c.json',*args,**kwargs)
    return old(p,*args,**kwargs)
Path.read_text=read
original=common.record
common.record=lambda n,v:original({'baseline_contacts.json':'baseline_contacts_c.json','native_checks_a.json':'native_checks_c.json'}[n],v)
text=old(common.H/'checks.py');token="bpy.data.objects[n].data.shape_keys.key_blocks]";assert text.count(token)==1
text=text.replace(token,"list(bpy.data.objects[n].data.shape_keys.key_blocks)[:source['cloth_values'].shape[2]]]",1)
exec(compile(text,str(common.H/'checks.py'),'exec'))
