"""Freeze the current 3D review evidence and update only owned ledger rows.

Shared documents can change in other chats. transformed() also supports a
temporary-index commit built from HEAD without capturing their edits.
"""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('delivery_board',ROOT/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
LEDGERS=('ISSUES.md','WORK_LOG.md','PROJECT_WORK_ITEMS.json','art/icon_bearer/ANIMATION_CHECKLIST.json','art/icon_bearer/ANIMATION_CHECKLIST.md','runtime/icon-bearer/VICTORY_TODO.md')
def transformed(files,current):
    data=json.loads(files['PROJECT_WORK_ITEMS.json']);parent=next(p for p in data['deliverables'] if p['id']=='U-ICO')
    item=next(p for p in parent['items'] if p['id']=='U-ICO-11')
    item['status']='open'
    item['evidence']='PROPOSED 3D R5: complete two sword raises with gentle standard waves, fresh native weighted banner/cape physics, production R96 team tint, preserved grips/fingers/feet and full four-view motion review. Saved-scene half-frame/geometry checks and R4 floor RED/R5 GREEN retained. Minor sewn shoulder-edge garment overlap is disclosed. Author 3D verdict, eight-facing private bank, native developer Cheer route, export/install and live acceptance remain open. See art/icon_bearer/review/victory_r1/README.md and CURRENT.json.'
    source='art/icon_bearer/review/victory_r1/CURRENT.json'
    if source not in parent['sources']:parent['sources'].append(source)
    raw=files['PROJECT_WORK_ITEMS.json'];nl=b'\r\n' if b'\r\n' in raw else b'\n';at=raw.index(b'"id": "U-ICO"')
    start=raw.rfind(nl+b'    {',0,at)+len(nl);end=raw.index(nl+b'    }',at)+len(nl)+5
    part=nl.join(('    '+s).encode('utf-8') for s in json.dumps(parent,ensure_ascii=False,indent=2).splitlines())
    changed=raw[:start]+part+raw[end:];assert json.loads(changed)==data;files['PROJECT_WORK_ITEMS.json']=changed
    issues=files['ISSUES.md'];lines=issues.splitlines(keepends=True)
    n=next(i for i,l in enumerate(lines) if l.startswith(b'| I-11 |'))
    nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n'
    lines[n]=('| I-11 | Icon Bearer has no installed victory animation and developer Cheer still needs its exact-unit route. | **OPEN / PROPOSED 3D R5 (2026-10-07).** Two sword raises and gentle standard waves; current equipment/grips, native cloth, approved team tint and complete four-view review. Floor RED/GREEN and saved half-frame/contact checks retained; minor sewn shoulder-edge overlap disclosed. Author 3D verdict, all-facing/mask private export, exact GM209 developer playback and game acceptance pending. No install in this round. [Review](art/icon_bearer/review/victory_r1/README.md), [current](art/icon_bearer/review/victory_r1/CURRENT.json). |').encode('utf-8')+nl
    issues=b''.join(lines);a=issues.index(board.START);b=issues.index(board.END)+len(board.END)
    if issues[b:b+1]==b'\n':b+=1
    files['ISSUES.md']=issues[:a]+board.render(data)+issues[b:]
    lines=files['WORK_LOG.md'].splitlines(keepends=True)
    work='| 2026-10-07 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Sword/banner cheer R1~~ | art/icon_bearer/review/victory_r1/, own I-11/U-ICO-11 evidence | PROPOSED R5: two sword raises/standard waves, complete native cloth and four-view production preview; grips/fingers/feet/32 meshes preserved, floor RED/GREEN checked. Minor fixed shoulder-edge garment contact disclosed. Author art verdict/export/private runtime route/install remain open; no game/desktop control. |'
    matches=[i for i,l in enumerate(lines) if b'| Sol (ChatGPT Codex, Icon Bearer chat) |' in l and (b'Sword/banner cheer R1' in l)]
    assert len(matches)<=1
    if matches:
        n=matches[0];nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n';lines[n]=work.encode()+nl
    else:lines.append(work.encode()+b'\n')
    files['WORK_LOG.md']=b''.join(lines)
    raw=files['art/icon_bearer/ANIMATION_CHECKLIST.json'];check=json.loads(raw)
    row={'id':'celebrate','label':'Victory: two sword raises and gentle standard waves','slots':'Dedicated private victory bank; not a native Healer state',
         'status':'proposed_3d','action':current['action'],'candidate_sha256':current['candidate_sha256'],
         'scene':'LOCAL_REVIEW_ROOT/icon_bearer_victory_r5/icon_bearer_victory_r5_LOCAL.blend','review':'review/victory_r1',
         'author_words':'Requested: raise his sword a couple times, for cheer; wave the banner a bit at the same time. No approval yet.',
         'open':'Author 3D verdict, all eight facings/masks, exact GM209 developer Cheer route, guarded install and live acceptance.'}
    old=next((x for x in check['rows'] if x['id']=='celebrate'),None)
    if old:old.clear();old.update(row)
    else:check['rows'].append(row)
    nl='\r\n' if b'\r\n' in raw else '\n';files['art/icon_bearer/ANIMATION_CHECKLIST.json']=(json.dumps(check,ensure_ascii=False,indent=1).replace('\n',nl)+nl).encode('utf-8')
    marker='## Victory review, 2026-10-07'
    for path,text in (
        ('art/icon_bearer/ANIMATION_CHECKLIST.md','Two sword raises and gentle standard waves are PROPOSED in 3D (R5); [review](review/victory_r1/README.md), [current](review/victory_r1/CURRENT.json). This is not author approval or installed Cheer. The earlier source-approval/export statements above are historical; current installation is recorded in runtime/units/installed.json and runtime/icon-bearer/installed.json. Existing approvals remain unchanged.'),
        ('runtime/icon-bearer/VICTORY_TODO.md','The author requested two sword raises with a little banner waving. A complete current-outfit native-cloth R5 candidate is PROPOSED for author 3D review: [review](../../art/icon_bearer/review/victory_r1/README.md), [current](../../art/icon_bearer/review/victory_r1/CURRENT.json). Exact palms/fingers/feet/geometry and approved team treatment are preserved; the small sewn shoulder-edge garment contact is disclosed. No sprite bank, developer playback or installation is added in this round. The absence facts above describe the installed baseline. I-11 remains OPEN.')):
        raw=files[path];txt=raw.decode('utf-8');nl='\r\n' if '\r\n' in txt else '\n'
        if marker in txt:txt=txt[:txt.index(marker)].rstrip()
        files[path]=(txt.rstrip()+nl+nl+marker+nl+nl+text+nl).encode('utf-8')
    return files

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scene-dir',required=True);ap.add_argument('--apply-ledgers',action='store_true');a=ap.parse_args()
    p=Path(a.scene_dir);receipt=json.loads((p/'receipt.json').read_text(encoding='utf-8'));audit=json.loads((p/'audit.json').read_text(encoding='utf-8'))
    media=json.loads((HERE/'media/media_receipt.json').read_text(encoding='utf-8'))
    assert media['candidate_sha256']==receipt['candidate_sha256']==audit['candidate_sha256']
    assert media['agent_review']!='pending','Review all decoded views before recording ready'
    current={'state':'PROPOSED_3D','author_review':'pending','export_authorized':False,'installed':False,
             'candidate_file':receipt['candidate_file'],'candidate_sha256':receipt['candidate_sha256'],'action':receipt['action'],
             'source_scene':receipt['source_scene'],'source_sha256':receipt['source_sha256'],
             'local_review_folder':'icon_bearer_victory_r5','body_action_frames':[85,175],'complete_review_frames':[85,220],
             'review_fps':30,'native_physics':True,'team_appearance':'Approved R96 .374/full-mask game multiply',
             'checks':audit['summary'],'open_visual_detail':'Small cloak sewn-shoulder-edge overlap with brown shoulder padding; inspected and disclosed, not silently passed.',
             'next':'Author 3D review, then private eight-facing victory/mask export and exact-unit developer Cheer implementation. No native healer state7.'}
    (HERE/'CURRENT.json').write_text(json.dumps(current,indent=2),encoding='utf-8')
    for name in ('receipt.json','audit.json','contact_locations.json','pole_floor.json'):
        if (p/name).exists():(HERE/name).write_bytes((p/name).read_bytes())
    if a.apply_ledgers:
        original={n:(ROOT/n).read_bytes() for n in LEDGERS};changed=transformed(dict(original),current)
        for n,raw in changed.items():
            assert (ROOT/n).read_bytes()==original[n],'Concurrent owned ledger write: '+n
            (ROOT/n).write_bytes(raw)
        print('Own victory rows updated; every other status/source approval preserved.')
