"""Correct the three measured residual grip gaps; retain the slower timing."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('smooth_downstroke.py');code=p.read_text()
changes=[
 ('dense_motion_report.json','smooth_motion_report.json'),
 ('dense_motion_verification.json','smooth_motion_verification.json'),
 ('Lord_R15_Smooth_Downstroke','Lord_R15_Refined_Downstroke'),
 ('len(affected)==6','len(affected)==3'),
 ("i=int(f*2);a=meta['samples'][i]['phase'];b=meta['samples'][min(88,i+1)]['phase']","i=int(f);a=meta['samples'][i]['phase'];b=meta['samples'][min(88,i+1)]['phase']"),
 ('(f*2%1)','(f%1)'),
 ("data['frames'][int(f)]","data['frames'][int(f/2)]"),
 ("meta['samples'][int(f*2)]","meta['samples'][int(f)]"),
 ("meta['samples'][min(88,int(f*2)+1)]","meta['samples'][min(88,int(f)+1)]"),
 ('k.co.x*=2;k.handle_left.x*=2;k.handle_right.x*=2;k.interpolation=\'LINEAR\'','k.interpolation=\'LINEAR\''),
 ("for r in samples:r['frame']*=2","for r in samples:r['frame']=float(r['frame'])"),
 ("(ROOT/'smooth_motion_report.json').write_text","(ROOT/'refined_motion_report.json').write_text")]
for old,new in changes:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
