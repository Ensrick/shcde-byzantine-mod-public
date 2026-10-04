from pathlib import Path
import json
p=json.loads((Path(__file__).resolve().parent/'probe.json').read_text())
for name,data in p['meshes'].items():
 print(name,data['modifiers'])
 for a in data['parts']:
  if a['bounds'][0][2]<.13 and any(n.startswith('foot') and w>15 for n,w in a['dominant']):
   print({k:(len(v) if k=='vertices' else v) for k,v in a.items()})
