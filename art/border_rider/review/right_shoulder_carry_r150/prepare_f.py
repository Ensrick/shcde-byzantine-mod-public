"""Final reconstruction from protected actors with complete fitted phases."""
from pathlib import Path
O=Path(__file__).resolve().parent
s=(O/'build_e.py').read_text().replace('refined_e.json','refined_f.json').replace('fitting_manifest_e.json','fitting_manifest_f.json').replace('R150E.blend','R150F.blend')
a='from refine_d import axis as refined_axis';assert s.count(a)==1;s=s.replace(a,'from refine_f import axis as refined_axis')
a="refined_axis(row['path'],phase,row['corrections'])";assert s.count(a)==1;s=s.replace(a,'refined_axis(row,phase)')
(O/'build_f.py').write_text(s,encoding='utf-8')
for name in ('audit','preservation_contract','render','compose'):
    s=(O/(name+'_e.py')).read_text().replace('manifest_e.json','manifest_f.json').replace('audit_e.json','audit_f.json').replace('contract_e.json','contract_f.json').replace('native_e','native_f').replace('carry_e.gif','carry_f.gif').replace('frames_e.jpg','frames_f.jpg').replace('turn_e.jpg','turn_f.jpg')
    if name=='audit':s=s.replace("label='c'","label='f'")
    (O/(name+'_f.py')).write_text(s,encoding='utf-8')
s=(O/'finish_records.py').read_text().replace('_e.json','_f.json').replace("'refined_d.json','native_agreement_c.json'","'refined_d.json','refined_e.json','native_agreement_c.json'")
(O/'finish_f.py').write_text(s,encoding='utf-8')
print('Final F recipes, no C/D/E overwrites.')
