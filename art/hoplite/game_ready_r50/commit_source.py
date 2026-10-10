"""Commit only owned delivery files, frozen inputs, and the R50 claim row."""
import json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out'])
paths=[p.relative_to(ROOT).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ('.py','.json','.cs','.csproj','.md')]
if '--recipes-only' not in sys.argv:
 paths+=list(data['inputs'])+[v['scene'] for v in data['patterns'].values()]
 paths+=[data['approved_dig_scene']['path'],data['approval']['path']]
claim=next(s for s in (ROOT/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if s.startswith('2026-10-10 Sol Hoplite R50 CLAIM:'))
spec=OUT/'source_commit_spec.json';msg=OUT/'source_commit_message.txt';spec.write_text(json.dumps({'whole':sorted(set(paths)),'rows':[{'path':'WORK_LOG.md','after':None,'text':claim}]},indent=2)+'\n')
msg.write_text('feat(hoplite): freeze approved digging and shield delivery recipes\n\nHoplite only: exact R47 motion, equipped R49 shield, six approved smooth shield paints, sleeve joins, existing action poses and ladder geometry. Runtime patch recipes target the captured ABI-migrated plugin without touching other unit behavior.\n\nAgent: Sol (ChatGPT Codex)\n')
subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(spec),str(msg)],check=True)
