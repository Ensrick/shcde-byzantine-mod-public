import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
text=(H/'arm_cloth_c.py').read_text()
for old,new in [('manifest_c.json','manifest_e.json'),('arm_cloth_checks_c.json','arm_cloth_checks_e.json')]:
    assert text.count(old)==1;text=text.replace(old,new,1)
exec(compile(text,str(H/'arm_cloth_c.py'),'exec'))
