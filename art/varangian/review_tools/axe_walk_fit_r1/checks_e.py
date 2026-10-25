import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
text=(H/'checks_c.py').read_text()
for old,new in [('manifest_c.json','manifest_e.json'),('baseline_contacts_c.json','baseline_contacts_e.json'),('native_checks_c.json','native_checks_e.json')]:
    assert text.count(old)==1;text=text.replace(old,new,1)
exec(compile(text,str(H/'checks_c.py'),'exec'))
