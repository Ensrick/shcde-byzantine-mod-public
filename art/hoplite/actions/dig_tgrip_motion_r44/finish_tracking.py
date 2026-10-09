"""Resume append/owned issue rows after foreign legacy-encoded Markdown appeared.

The native artifacts, JSON tracking and one-shot cleanup already completed.
Preserve every foreign byte; never re-encode shared Markdown to fix another writer.
"""
import ast,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
tree=ast.parse((H/'finish_review.py').read_text(encoding='utf-8'));values={}
for node in tree.body:
 if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant):
  for target in node.targets:
   if isinstance(target,ast.Name) and target.id in ('result','decision'):values[target.id]=node.value.value
assert len(values)==2
for file,key in (('WORK_LOG.md','result'),('DESIGN.md','decision')):
 p=ROOT/file;line=values[key].encode('utf-8')
 if line not in p.read_bytes().splitlines():p.open('ab').write(b'\n'+line+b'\n')
issues=ROOT/'ISSUES.md';before=issues.read_bytes();subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],cwd=ROOT,check=True,capture_output=True)
def own(line):return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
new={x.split(b'|')[1].strip():x for x in issues.read_bytes().splitlines() if own(x)};assert len(new)==2
lines=before.splitlines(keepends=True)
for i,line in enumerate(lines):
 if own(line):lines[i]=new[line.split(b'|')[1].strip()]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
issues.write_bytes(b''.join(lines));print('Owned Hoplite logs/issue rows appended; foreign bytes preserved.')
