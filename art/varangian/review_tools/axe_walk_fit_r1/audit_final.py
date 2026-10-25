import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
text=(H/'audit_c.py').read_text()
for before,after in [('manifest_c.json','manifest_e.json'),('asset_articulation_checks_c.json','asset_articulation_checks_e.json')]:
    assert text.count(before)==1;text=text.replace(before,after,1)
exec(compile(text,str(H/'audit_c.py'),'exec'))
