"""Preserve C; retain full follow over the shoulder cap with center/back pins."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
text=(H/'build_c.py').read_text()
changes=[('*smooth((1.68-v[:,2])/.13)',''),('candidate_c.blend','candidate_d.blend'),('manifest_c.json','manifest_d.json'),('neck/midline/lower-back fade to zero','midline/lower-back fade to zero; shoulder cap follows completely')]
for old,new in changes:
    assert text.count(old)==1,old;text=text.replace(old,new,1)
exec(compile(text,str(H/'build_c.py'),'exec'))
