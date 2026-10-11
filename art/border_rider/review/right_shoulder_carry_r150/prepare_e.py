"""Explicit, unique recipe substitutions; retain all C/D evidence."""
from pathlib import Path
O=Path(__file__).resolve().parent
def replace(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
s=(O/'refine_d.py').read_text()
s=replace(s,'refined_d.json','refined_e.json')
s=replace(s,"a,below=axis(row['path'],f,fixes+[candidate])","phase=691+bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys.eval_time/10;a,below=axis(row['path'],phase,fixes+[candidate])")
s=replace(s,'(-8,-6,-4,-2,-1,0,1,2,4,6,8)','(-20,-15,-10,-8,-6,-4,-2,-1,0,1,2,4,6,8,10,15,20)')
s=replace(s,'(-10,-6,-4,-2,0,2,4,6,10)','(-20,-15,-10,-6,-4,-2,0,2,4,6,10,15,20)')
(O/'refine_e.py').write_text(s,encoding='utf-8')
s=(O/'build_d.py').read_text().replace('refined_d.json','refined_e.json').replace('fitting_manifest_d.json','fitting_manifest_e.json').replace('R150D.blend','R150E.blend')
s=replace(s,"axis,below=refined_axis(row['path'],f,row['corrections'])","phase=691+clock.eval_time/10;axis,below=refined_axis(row['path'],phase,row['corrections'])")
(O/'build_e.py').write_text(s,encoding='utf-8')
for name in ('audit','preservation_contract','render','compose'):
    s=(O/(name+'_d.py')).read_text().replace('manifest_d.json','manifest_e.json').replace('audit_d.json','audit_e.json').replace('contract_d.json','contract_e.json').replace('native_d','native_e').replace('carry_d.gif','carry_e.gif').replace('frames_d.jpg','frames_e.jpg').replace('turn_d.jpg','turn_e.jpg')
    (O/(name+'_e.py')).write_text(s,encoding='utf-8')
print('New E probe uses actual source-clock phase at wrap; D preserved.')
