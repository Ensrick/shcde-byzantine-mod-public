from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
from materials import yellow_white_paint
case=json.loads((H/'case.json').read_text());keys={'chevrons_gold','diagonal_gold','chi_rho_gold','cross_bs_gold','four_discs_gold','chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star'};rows=[]
for v in case['shields']:
 if v['key'].split('/')[-1]not in keys:continue
 bpy.ops.wm.open_mainfile(filepath=str(R/v['library']));materials={m.name:m for o in bpy.data.objects if o.type=='MESH'for m in o.data.materials if m}
 targets=[m for name,m in materials.items()if any(x in name.lower()for x in ['paint','pattern'])and'Team_Paint'not in name];assert targets,v['key']
 copied=[yellow_white_paint(m)for m in targets];rows.append({'key':v['key'],'original_materials':[m.name for m in targets],'controls':[m['R114_yellow_exception_controls']for m in copied]})
(H/'yellow_preflight.json').write_text(json.dumps(rows,indent=2)+'\n');print('## R114 all gold design native White routes preflighted',len(rows),flush=True)
