"""Exercise actual scoped evidence editor on HEAD/index/working JSON bytes."""
from pathlib import Path
import ast,json,re,subprocess,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
def editor(path):
 tree=ast.parse(path.read_text(encoding='utf8'));nodes=[]
 for n in tree.body:
  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets):nodes.append(n)
  elif isinstance(n,ast.AugAssign) and isinstance(n.target,ast.Name) and n.target.id=='note':nodes.append(n)
  elif isinstance(n,ast.FunctionDef) and n.name in ['owned','json_evidence_spans']:nodes.append(n)
 scope={'json':json,'re':re,'rel':H.relative_to(R).as_posix()};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope);return scope
def blank_owned(raw):
 text=raw.decode('utf8');spans=candidate['json_evidence_spans'](text)
 for start,end,value in sorted(spans,reverse=True):text=text[:start]+'"OWNED_VALUE"'+text[end:]
 return text.encode('utf8')
candidate=editor(H/'record.py');baseline=editor(H/'_work/record_failed_json_escape.py');results=[]
for label,args in [('HEAD',['git','show','HEAD:PROJECT_WORK_ITEMS.json']),('index',['git','show',':PROJECT_WORK_ITEMS.json']),('working',None)]:
 raw=(R/'PROJECT_WORK_ITEMS.json').read_bytes() if args is None else subprocess.check_output(args,cwd=R)
 try:baseline['owned']('PROJECT_WORK_ITEMS.json',raw);red=False
 except AssertionError:red=True
 actual=candidate['owned']('PROJECT_WORK_ITEMS.json',raw);expected=json.loads(raw);cat=next(x for x in expected['deliverables'] if x['id']=='U-CAT')
 cat['current_parts']+=candidate['note']
 for item in cat['items']:
  if item['id'] in ['U-CAT-02','U-CAT-03','U-CAT-05']:item['evidence']+=candidate['note']
 assert json.loads(actual)==expected
 assert blank_owned(actual)==blank_owned(raw),'unowned JSON bytes changed'
 results.append({'version':label,'baseline_refused':red,'candidate_pass':True,'unowned_values_and_surrounding_bytes_equal':True,'input_sha256':hashlib.sha256(raw).hexdigest()})
assert any(r['baseline_refused'] for r in results)
def prune_rows(raw,path):
 lines=raw.splitlines(keepends=True)
 def own(line):
  if path=='ISSUES.md':return line.startswith(b'| U-CAT |') or any(line.startswith(('| '+k+' -').encode()) for k in ['U-CAT-02','U-CAT-03','U-CAT-05'])
  return b'Codex cataphract R96' in line and b'CLAIM:' in line or b'R95 shown approvals and R96 offline walk pilot' in line
 return b''.join(l for l in lines if not own(l))
markdown=[];utf8_baseline=editor(H/'_work/record_failed_utf8.py')
for path in ['ISSUES.md','WORK_LOG.md','DESIGN.md']:
 for label,args in [('HEAD',['git','show','HEAD:'+path]),('index',['git','show',':'+path]),('working',None)]:
  raw=(R/path).read_bytes() if args is None else subprocess.check_output(args,cwd=R);actual=candidate['owned'](path,raw);red=False
  try:utf8_baseline['owned'](path,raw)
  except UnicodeDecodeError:red=True
  if path=='DESIGN.md':assert actual.startswith(raw),'unowned design prefix changed'
  else:assert prune_rows(actual,path)==prune_rows(raw,path),'unowned Markdown bytes or line endings changed'
  markdown.append({'path':path,'version':label,'utf8_baseline_refused':red,'candidate_pass':True,'unowned_bytes_equal':True})
assert any(r['utf8_baseline_refused'] for r in markdown)
(H/'commit_regression.json').write_text(json.dumps({'results':results,'markdown_results':markdown,'scope':'Actual row editor with real HEAD/index/working JSON and Markdown inputs; no refs/index/working files written. Does not test concurrency or full commit transaction.'},indent=2)+'\n',encoding='utf8')
print('RED JSON/UTF8 refusals reproduced; GREEN preserves unowned bytes across12 HEAD/index/working inputs')
