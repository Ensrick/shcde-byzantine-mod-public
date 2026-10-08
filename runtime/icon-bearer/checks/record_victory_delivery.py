"""Update only owned Cheer approval/export/install rows in shared ledgers."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
CASE=ROOT/'art/icon_bearer/review/victory_r8'
LEDGERS=('PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md',
 'art/icon_bearer/ANIMATION_CHECKLIST.json','art/icon_bearer/ANIMATION_CHECKLIST.md',
 'runtime/icon-bearer/VICTORY_TODO.md')
spec=importlib.util.spec_from_file_location('board',ROOT/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)

def transformed(files,current):
 installed=current.get('installed',False)
 stage='INSTALLED 0.1.5' if installed else 'EXPORTED / candidate 0.1.5'
 evidence=(f'Author approved exact R11 on2026-10-08: "Fine good enough, get it installed". {stage}: 136 phases at30fps x eight facings, source team masks R96 .374/full strength and native cloth throughf220. Private companion playback reads the existing developer Cheer clock and exact living Icon Bearer identity; no Healer state7 or new native hook. Actual0.1.4 Paint RED/candidate GREEN,2190 production managed loader/paint checks in desktop and installed game Mono, protected compiled native/combat/pace/size38 methods unchanged; complete atlas and dependency gates. Native-menu BroadCheer enabled at installation. Existing attacks, movement, deaths, aura, voices and other units preserved. Author in-game verdict remains pending. See runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md and art/icon_bearer/review/victory_r8/CURRENT.json.')
 integration=''
 if current.get('install_compatibility')=='blocked':
  integration=' Whole-install ABI BLOCKED by '+', '.join(current['integration_blockers'])+'; cheer controller itself passes. Shared owner migration belongs to Sentinel chat; no parallel owner install. See CHEER_INSTALL_VERIFICATION_2026-10-08.json.'
 elif current.get('install_compatibility')=='passed':
  integration=' Post-install whole-install ABI/native-site audit PASS; see CHEER_INSTALL_VERIFICATION_2026-10-08.json. Live feature acceptance remains pending.'
 evidence+=integration
 data=json.loads(files['PROJECT_WORK_ITEMS.json']);parent=next(p for p in data['deliverables'] if p['id']=='U-ICO')
 item=next(i for i in parent['items'] if i['id']=='U-ICO-11');item.update(status='QA',evidence=evidence)
 parent['remaining']=parent['remaining'].replace('Explicitly missing victory motion/developer Cheer (I-11).','Author in-game review of approved R11 victory/developer Cheer (I-11).')
 for source in ('runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md','art/icon_bearer/review/victory_r8/CURRENT.json'):
  if source not in parent['sources']:parent['sources'].append(source)
 raw=files['PROJECT_WORK_ITEMS.json'];nl=b'\r\n' if b'\r\n' in raw else b'\n';at=raw.index(b'"id": "U-ICO"')
 a=raw.rfind(nl+b'    {',0,at)+len(nl);b=raw.index(nl+b'    }',at)+len(nl)+5
 part=nl.join(('    '+s).encode() for s in json.dumps(parent,ensure_ascii=False,indent=2).splitlines())
 changed=raw[:a]+part+raw[b:];assert json.loads(changed)==data;files['PROJECT_WORK_ITEMS.json']=changed
 lines=files['ISSUES.md'].splitlines(keepends=True)
 n=next(i for i,l in enumerate(lines) if l.startswith(b'| I-11 |'))
 nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n'
 lines[n]=(f'| I-11 | Icon Bearer victory motion and developer Cheer. | **QA / {stage} (2026-10-08).** Exact R11 author approved; complete1088-frame bank and native-cloth recovery. Actual prior missing playback RED/new production loader/paint GREEN in desktop and installed Mono; native state/healing/combat/size preserved. Author in-game verdict pending. [Release](runtime/icon-bearer/CHEER_RELEASE_2026-10-08.md), [current](art/icon_bearer/review/victory_r8/CURRENT.json). |').encode()+nl
 text=b''.join(lines);a=text.index(board.START);b=text.index(board.END)+len(board.END)
 if text[b:b+1]==b'\n':b+=1
 files['ISSUES.md']=text[:a]+board.render(data)+text[b:]
 lines=files['WORK_LOG.md'].splitlines(keepends=True)
 matches=[i for i,l in enumerate(lines) if b'Install approved R11 cheer' in l]
 assert len(matches)<=1
 n=matches[0] if matches else len(lines)
 task='~~Install approved R11 cheer~~' if installed else 'Install approved R11 cheer'
 row=(f'| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | {task} | runtime/icon-bearer/, runtime/preview/tools/unit_icon_bearer_victory.py, own I-11/U-ICO-11 | {stage}: exact R11 source approved; complete private eight-facing cheer/cloth/masks/shadows, production RED/GREEN and managed/native/dependency gates. Companion-only route, no new native hook or other-unit art change. Required bootstrap maintained; native-menu BroadCheer enabled on install. Live author review pending; no game/desktop control.{integration} |\n').encode()
 if matches:lines[n]=row
 else:lines.append(row)
 files['WORK_LOG.md']=b''.join(lines)
 raw=files['art/icon_bearer/ANIMATION_CHECKLIST.json'];check=json.loads(raw)
 row=next(r for r in check['rows'] if r['id']=='celebrate')
 row.update(status='approved',author_words='2026-10-08: Fine good enough, get it installed',
  delivery_stage=stage,open='Author in-game Cheer playback/return-to-idle verdict; no victory voice requested.')
 files['art/icon_bearer/ANIMATION_CHECKLIST.json']=(json.dumps(check,ensure_ascii=False,indent=1)+'\n').encode()
 marker='## Approved cheer delivery, 2026-10-08'
 for path in ('art/icon_bearer/ANIMATION_CHECKLIST.md','runtime/icon-bearer/VICTORY_TODO.md'):
  text=files[path].decode();nl='\r\n' if '\r\n' in text else '\n'
  if marker in text:text=text[:text.index(marker)].rstrip()
  files[path]=(text.rstrip()+nl+nl+marker+nl+nl+evidence+nl).encode()
 return files

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--installed',action='store_true');args=ap.parse_args()
 p=CASE/'CURRENT.json';current=json.loads(p.read_text());assert current['author_review']=='approved' and current['export_authorized']
 manifest=json.loads((ROOT/'runtime/preview/out/identity_units/IconBearerVictory/body_bedouin_healer/manifest.json').read_text())
 current.update(state='INSTALLED' if args.installed else 'EXPORTED',installed=args.installed,
  sprite_export={'unit':manifest['unit'],'frames':manifest['frames'],'frames_sha256':manifest['framesSha256'],'fps':30,'facings':8},
  next='Author in-game Cheer playback and recovery verdict.' if args.installed else 'Committed-source companion installation, then author in-game Cheer verdict.')
 if args.installed:
  receipt=json.loads((ROOT/'runtime/icon-bearer/installed.json').read_text());assert receipt['version']=='0.1.5' and receipt['state']=='INSTALLED'
  current['install_source_commit']=receipt['sourceCommit'];current['installed_version']='0.1.5';current['live_acceptance']='pending'
 original={n:(ROOT/n).read_bytes() for n in LEDGERS};changed=transformed(dict(original),current)
 for n,raw in changed.items():
  assert (ROOT/n).read_bytes()==original[n],'Concurrent ledger edit: '+n
  (ROOT/n).write_bytes(raw)
 p.write_text(json.dumps(current,indent=2)+'\n')
 print('Owned Cheer approval/export/install rows updated; author game acceptance remains pending.')
