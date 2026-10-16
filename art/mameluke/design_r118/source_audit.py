"""Cover every approved palette and every selector without generating media."""
from pathlib import Path
import sys,json
H=Path(__file__).parent;sys.path.insert(0,str(H))
from variant_scene import *
receipt=H/'all_palette_source_audit.json';rows=json.loads(receipt.read_text())['cases'] if receipt.exists() else [];index=0
for style in OPTIONS['style']:
 for finish in OPTIONS['finish']:
  for trim in OPTIONS['trim']:
   selection=dict(style=style,finish=finish,trim=trim,weapon=OPTIONS['weapon'][index%2],team=OPTIONS['team'][index%8],coat=OPTIONS['coat'][index%5])
   if index<len(rows):assert rows[index]['selection']==selection;index+=1;continue
   report=setup(selection);rows.append(report);receipt.write_text(json.dumps({'cases':rows,'complete':False,'rendered':False},indent=2)+'\n');index+=1;print('## native palette/source audit',index,selection,flush=True)
assert len(rows)==20
(H/'all_palette_source_audit.json').write_text(json.dumps({'cases':rows,'complete':True,'rendered':False,'scope':'Every approved armor/trim palette; both loadouts, all eight team-color branches and all five native solid-coat shaders. No claim of visual approval or full Cartesian-product game/export verification.'},indent=2)+'\n')
