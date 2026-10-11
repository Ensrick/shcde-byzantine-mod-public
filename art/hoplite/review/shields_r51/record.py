"""Reopen only the Hoplite shield item, preserving shared staging and other rows."""
import copy
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).absolute().parent
ROOT=HERE.parents[3]
OUT=Path('C:/CodexArtReviews/hoplite_shields_r51')
shutil.copy2(OUT/'evidence.json',HERE/'evidence.json')
base=(ROOT/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8')
old=json.loads(base)
new=copy.deepcopy(old)
hop=next(p for p in new['deliverables'] if p['id']=='U-HOP')
oldhop=next(p for p in old['deliverables'] if p['id']=='U-HOP')
item=next(i for i in hop['items'] if i['id']=='U-HOP-04')
olditem=next(i for i in oldhop['items'] if i['id']=='U-HOP-04')
note=('2026-10-11 author rejects shield appearance: "The shields are not right. '
      "Let's review the shields again"+'. R51 reopens shield review; all545 installed '
      'R50 hashes and six frozen source scenes match. Six-design source close-ups, '
      'installed red/blue/yellow and eight alert facings in '
      'art/hoplite/review/shields_r51/README.md. Specific correction pending; '
      'prior source approvals and R50 receipt retained; no game/art changes.')
item['status']='open'
item['evidence']+=' '+note
hop['remaining']+=' Shield appearance rejected 2026-10-11; R51 review and correction pending.'
indent=re.search(r'^(\s*)"id": "U-HOP-04",',base,re.M).group(1)
# The opening object uses one indentation level less than its fields.
prefix=indent[:-2]
def block(value):
    return prefix+json.dumps(value,ensure_ascii=False,indent=2).replace('\n','\n'+prefix)
assert base.count(block(olditem))==1
replacements=[[block(olditem),block(item)],
    [json.dumps(oldhop['remaining']),json.dumps(hop['remaining'])]]
spec=importlib.util.spec_from_file_location('shield_items',ROOT/'tools/project_work_items.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
render_old=mod.render(old).decode().splitlines()
render_new=mod.render(new).decode().splitlines()
issue_replacements=[]
for prefix in ('| U-HOP |','| U-HOP-04 -'):
    a=next(l for l in render_old if l.startswith(prefix))
    b=next(l for l in render_new if l.startswith(prefix))
    issue_replacements.append([a,b])
rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':replacements},
      {'path':'ISSUES.md','text':'','replace':issue_replacements},
      {'path':'WORK_LOG.md','after':None,'text':'2026-10-11 Sol Hoplite R51 shield REVIEW: '+note},
      {'path':'art/hoplite/APPROVALS.md','after':None,'text':'2026-10-11 Hoplite shield live acceptance REOPENED: '+note}]
case={'whole':[str(p.relative_to(ROOT)).replace('\\','/') for p in HERE.iterdir() if p.is_file()], 'rows':rows}
(OUT/'record_spec.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
(OUT/'record_message.txt').write_text('review(hoplite): reopen shields and show installed designs\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(OUT/'record_spec.json'),str(OUT/'record_message.txt')],check=True)
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],check=True)
