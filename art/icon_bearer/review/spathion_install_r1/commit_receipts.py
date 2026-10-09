"""Commit just Icon Bearer receipt rows when shared HEAD/index/live baselines differ.

Each version retains its own foreign rows and formatting. Same private-index/CAS
protocol as tools/git/rowcommit.py, with semantic selectors for the owned unit.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from install_bundle import REPO, object_span

ap = argparse.ArgumentParser()
ap.add_argument('parts', type=Path)
ap.add_argument('--repo', type=Path, help='Isolated Git fixture repository for regression checks')
args = ap.parse_args()
if args.repo:
    REPO = args.repo.resolve()
parts = json.loads(args.parts.read_text())
owner_path = 'runtime/units/installed.json'
controller_path = 'runtime/icon-bearer/installed.json'
proof_path = 'art/icon_bearer/review/spathion_install_r1/INSTALL_VERIFICATION.json'

def git(*args, data=None, env=None):
    p = subprocess.run(['git', '-C', str(REPO), *args], input=data, capture_output=True, env=env)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace'))
    return p.stdout

def rewrite(raw):
    nl = '\r\n' if b'\r\n' in raw else '\n'
    text = raw.decode('utf-8'); doc = json.loads(text)
    selected = [e for e in doc['files'] if e['path'].replace('\\','/').startswith('units/IconBearer/body_bedouin_healer/')]
    assert selected
    spans = [object_span(text, e) for e in selected]
    a,b = min(a for a,b in spans), max(b for a,b in spans)
    assert json.loads('[' + text[a:b] + ']') == selected
    entries = ',\n    '.join(json.dumps(e, indent=2).replace('\n','\n    ') for e in parts['entries']).replace('\n',nl)
    summary = next(u for u in doc['units'] if u['unit'] == 'IconBearer')
    x,y = object_span(text, summary)
    replacements = [(a,b,entries), (x,y,json.dumps(parts['summary'],indent=2).replace('\n','\n    ').replace('\n',nl))]
    key = 'iconBearerSpathionArt'
    if key in doc:
        x,y = object_span(text, doc[key]); replacements.append((x,y,json.dumps(parts['metadata'])))
    for a,b,value in sorted(replacements,reverse=True):
        text = text[:a] + value + text[b:]
    if key not in doc:
        anchor = '"schema": "byzantine_units_installed/1",'
        assert text.count(anchor) == 1
        text = text.replace(anchor,anchor+nl+'  "'+key+'": '+json.dumps(parts['metadata'])+',')
    new = json.loads(text)
    def foreign(d):
        return {**{k:v for k,v in d.items() if k not in ('files','units',key)},
                'files':[e for e in d['files'] if not e['path'].replace('\\','/').startswith('units/IconBearer/body_bedouin_healer/')],
                'units':[u for u in d['units'] if u['unit'] != 'IconBearer']}
    assert foreign(doc) == foreign(new), 'Foreign receipt rows changed'
    return text.encode('utf-8')

head = git('rev-parse','HEAD').decode().strip()
live_path = REPO / owner_path; live_before = live_path.read_bytes()
live_after = rewrite(live_before)
private = str(Path(tempfile.mkdtemp(prefix='ib-spathion-receipt-')) / 'index')
env = dict(os.environ,GIT_INDEX_FILE=private)
git('read-tree',head,env=env)
def blob(raw):
    return git('hash-object','-w','--stdin',data=raw).decode().strip()
owner_head = blob(rewrite(git('show',head+':'+owner_path)).replace(b'\r\n',b'\n'))
owner_index = blob(rewrite(git('show',':'+owner_path)).replace(b'\r\n',b'\n'))
updates = {owner_path:owner_head}
new_files = {controller_path:Path(parts['controller']).read_bytes(), proof_path:(REPO/proof_path).read_bytes()}
for path, raw in new_files.items():
    updates[path] = blob(raw.replace(b'\r\n',b'\n'))
for path, digest in updates.items():
    git('update-index','--add','--cacheinfo',f'100644,{digest},{path}',env=env)
tree = git('write-tree',env=env).decode().strip()
commit = git('commit-tree',tree,'-p',head,data=b'Record installed Icon Bearer spathion and owned receipt rows\n\nAgent: Sol\n').decode().strip()
assert live_path.read_bytes() == live_before, 'Shared receipt changed before promotion'
git('update-ref','HEAD',commit,head)
for path, digest in {**updates,owner_path:owner_index}.items():
    git('update-index','--add','--cacheinfo',f'100644,{digest},{path}')
live_path.write_bytes(live_after)
for path,raw in new_files.items():
    (REPO/path).write_bytes(raw)
print('committed',commit[:10],'; foreign HEAD/index/live owner rows retained independently')
