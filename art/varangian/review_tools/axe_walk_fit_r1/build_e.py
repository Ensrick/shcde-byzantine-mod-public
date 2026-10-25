"""Fit the diagnosed wrap hem with an actual shoulder-relative cloth field."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
text=(H/'build_c.py').read_text()
changes=[('*smooth((1.68-v[:,2])/.13)',''),('smooth((v[:,2]-1.20)/.15)','smooth((v[:,2]-(before[2,3]-.32))/.15)'),('candidate_c.blend','candidate_e.blend'),('manifest_c.json','manifest_e.json'),('neck/midline/lower-back fade to zero','midline pin and shoulder-relative lower-back fade (320..170mm below measured shoulder); no fixed world-height assumption')]
for old,new in changes:
    assert text.count(old)==1,old;text=text.replace(old,new,1)
exec(compile(text,str(H/'build_c.py'),'exec'))
