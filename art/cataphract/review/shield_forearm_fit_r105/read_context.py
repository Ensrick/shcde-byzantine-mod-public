from pathlib import Path
import json
R=Path.cwd()
data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf8'))
def walk(v):
 if isinstance(v,dict):
  if str(v.get('id','')).startswith('U-CAT'): print(json.dumps(v,ensure_ascii=False))
  for x in v.values():walk(x)
 elif isinstance(v,list):
  for x in v:walk(x)
walk(data)
