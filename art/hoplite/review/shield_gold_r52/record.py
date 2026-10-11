"""Record only the Hoplite gold review and its owned work-item row."""
import copy
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).absolute().parent
ROOT=HERE.parents[3]
OUT=Path('C:/CodexArtReviews/hoplite_shield_gold_r52')
raw=(ROOT/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8')
old=json.loads(raw);new=copy.deepcopy(old)
parent=next(p for p in new['deliverables'] if p['id']=='U-HOP')
oldparent=next(p for p in old['deliverables'] if p['id']=='U-HOP')
item=next(i for i in parent['items'] if i['id']=='U-HOP-04')
olditem=next(i for i in oldparent['items'] if i['id']=='U-HOP-04')
note=('2026-10-11 author specifies white flower/crescent and Sentinel-comparable gold '
    'on Chi-Rho, crosses/Bs/discs and compass edge ornament. R52 isolated source '
    'candidate replaces #fff0bd with Sentinel R63 #f1be6a. Four saved/reopened '
    'material-only checks and yellow/blue/red Sentinel/Hoplite source comparisons '
    'complete; art/hoplite/review/shield_gold_r52/README.md. Author preview verdict, '
    'export and install pending; existing game and Sentinel untouched.')
item['evidence']+=' '+note
item['acceptance']='Author confirms Sentinel-comparable gold on Chi-Rho/crosses/Bs/discs/compass edging, white flower/crescent, all six readable on team colors and optional beard; no blank spawns. Approve source and current installed result separately.'
parent['remaining']=parent['remaining'].replace('Shield appearance rejected 2026-10-11; R51 review and correction pending.',
    'Shield appearance rejected 2026-10-11; R52 Sentinel-gold source preview awaits author verdict and export/install.')
indent=re.search(r'^(\s*)"id": "U-HOP-04",',raw,re.M).group(1)[:-2]
def block(value):return indent+json.dumps(value,ensure_ascii=False,indent=2).replace('\n','\n'+indent)
assert raw.count(block(olditem))==1
replacements=[[block(olditem),block(item)],[json.dumps(oldparent['remaining']),json.dumps(parent['remaining'])]]
sp=importlib.util.spec_from_file_location('gold_items',ROOT/'tools/project_work_items.py')
mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
oldrows=mod.render(old).decode().splitlines();newrows=mod.render(new).decode().splitlines()
issue=[]
for prefix in ('| U-HOP |','| U-HOP-04 -'):
    issue.append([next(r for r in oldrows if r.startswith(prefix)),next(r for r in newrows if r.startswith(prefix))])
spec={'whole':[p.relative_to(ROOT).as_posix() for p in HERE.iterdir() if p.is_file()],
    'rows':[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':replacements},
      {'path':'ISSUES.md','text':'','replace':issue},
      {'path':'WORK_LOG.md','after':None,'text':'2026-10-11 Sol Hoplite R52 source REVIEW: '+note},
      {'path':'art/hoplite/APPROVALS.md','after':None,'text':'2026-10-11 Hoplite R52 gold SOURCE REVIEW PENDING: '+note}]}
(OUT/'record_spec.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
(OUT/'record_message.txt').write_text('art(hoplite): preview Sentinel-matched gold on three teams\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(OUT/'record_spec.json'),str(OUT/'record_message.txt')],check=True)
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],check=True)
