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
    item['evidence']='PROPOSED 3D R7: sharper two sword raises and stronger standard movement accent together, with deeper middle dip and increased chest/head motion; fresh native weighted banner/cape physics, approved R96 tint and preserved grips/fingers/feet/geometry. Actual R5/R6 synchronization RED and R7 GREEN, floor and saved geometry/half-frame checks retained; complete four-view motion inspected. Author 3D verdict, eight-facing private bank, developer Cheer route, export/install and live acceptance remain open. See art/icon_bearer/review/victory_r6/README.md and CURRENT.json.'
    source='art/icon_bearer/review/victory_r6/CURRENT.json'
    if source not in parent['sources']:parent['sources'].append(source)
    raw=files['PROJECT_WORK_ITEMS.json'];nl=b'\r\n' if b'\r\n' in raw else b'\n';at=raw.index(b'"id": "U-ICO"')
    start=raw.rfind(nl+b'    {',0,at)+len(nl);end=raw.index(nl+b'    }',at)+len(nl)+5
    part=nl.join(('    '+s).encode('utf-8') for s in json.dumps(parent,ensure_ascii=False,indent=2).splitlines())
    changed=raw[:start]+part+raw[end:];assert json.loads(changed)==data;files['PROJECT_WORK_ITEMS.json']=changed
    issues=files['ISSUES.md'];lines=issues.splitlines(keepends=True)
    n=next(i for i,l in enumerate(lines) if l.startswith(b'| I-11 |'))
    nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n'
    lines[n]=('| I-11 | Icon Bearer has no installed victory animation and developer Cheer still needs its exact-unit route. | **OPEN / PROPOSED 3D R7 (2026-10-07).** More vigorous two raises, synchronized sword/banner accents, fresh native cloth and complete four-view production review. R5/R6 timing RED and R7 GREEN retained; grips/fingers/feet/geometry and floor preserved. Author verdict, all-facing/mask private export, exact GM209 developer playback and game acceptance pending. No install in this round. [Review](art/icon_bearer/review/victory_r6/README.md), [current](art/icon_bearer/review/victory_r6/CURRENT.json). |').encode('utf-8')+nl
    issues=b''.join(lines);a=issues.index(board.START);b=issues.index(board.END)+len(board.END)
    if issues[b:b+1]==b'\n':b+=1
    files['ISSUES.md']=issues[:a]+board.render(data)+issues[b:]
    lines=files['WORK_LOG.md'].splitlines(keepends=True)
    work='| 2026-10-07 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Cheer R6 synchronization/vigor~~ | art/icon_bearer/review/victory_r6/, own I-11/U-ICO-11 evidence | PROPOSED R7: two vigorous synchronized sword/banner accents, complete fresh native cloth and four-view production preview; grips/fingers/feet/geometry preserved, timing RED/GREEN and floor checked. R5 frozen. Author art verdict/export/private runtime route/install remain open; no game/desktop control. |'
    matches=[i for i,l in enumerate(lines) if b'| Sol (ChatGPT Codex, Icon Bearer chat) |' in l and (b'Cheer R6 synchronization/vigor' in l)]
    assert len(matches)<=1
    if matches:
        n=matches[0];nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n';lines[n]=work.encode()+nl
    else:lines.append(work.encode()+b'\n')
    files['WORK_LOG.md']=b''.join(lines)
    raw=files['art/icon_bearer/ANIMATION_CHECKLIST.json'];check=json.loads(raw)
    row={'id':'celebrate','label':'Victory: vigorous synchronous sword and standard raises','slots':'Dedicated private victory bank; not a native Healer state',
         'status':'proposed_3d','action':current['action'],'candidate_sha256':current['candidate_sha256'],
         'scene':'LOCAL_REVIEW_ROOT/icon_bearer_victory_r7/icon_bearer_victory_r7_LOCAL.blend','review':'review/victory_r6',
         'author_words':'Requested: a little more vim and vigor, more motion jerking; both hands act together, not one then the other. No approval yet.',
         'open':'Author 3D verdict, all eight facings/masks, exact GM209 developer Cheer route, guarded install and live acceptance.'}
    old=next((x for x in check['rows'] if x['id']=='celebrate'),None)
    if old:old.clear();old.update(row)
    else:check['rows'].append(row)
    nl='\r\n' if b'\r\n' in raw else '\n';files['art/icon_bearer/ANIMATION_CHECKLIST.json']=(json.dumps(check,ensure_ascii=False,indent=1).replace('\n',nl)+nl).encode('utf-8')
    marker='## Vigorous synchronized victory review, 2026-10-07'
    for path,text in (
        ('art/icon_bearer/ANIMATION_CHECKLIST.md','R5 received further direction: more vigor and both hands together. The complete R7 correction is PROPOSED in 3D; [review](review/victory_r6/README.md), [current](review/victory_r6/CURRENT.json). Exact saved sword/standard peaks now coincide, stronger torso and standard movement has fresh cloth. Historical R5 scene/media remain protected. No export/install/author acceptance yet; existing other-action approvals unchanged.'),
        ('runtime/icon-bearer/VICTORY_TODO.md','More vigorous synchronized sword/banner R7 is PROPOSED for 3D review: [review](../../art/icon_bearer/review/victory_r6/README.md), [current](../../art/icon_bearer/review/victory_r6/CURRENT.json). R5/R6 peak timing fails the saved-action regression; R7 passes. No sprite bank, developer playback or installation added. The absence facts above still describe the installed baseline. I-11 remains OPEN.')):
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
             'local_review_folder':'icon_bearer_victory_r7','body_action_frames':[85,175],'complete_review_frames':[85,220],
             'review_fps':30,'native_physics':True,'team_appearance':'Approved R96 .374/full-mask game multiply',
             'checks':audit['summary'],'open_visual_detail':media.get('open_visual_detail'),
             'next':'Author 3D review, then private eight-facing victory/mask export and exact-unit developer Cheer implementation. No native healer state7.'}
    (HERE/'CURRENT.json').write_text(json.dumps(current,indent=2),encoding='utf-8')
    for name in ('receipt.json','audit.json','contact_locations.json','pole_floor.json','sync_candidate.json','sync_final.json'):
        if (p/name).exists():(HERE/name).write_bytes((p/name).read_bytes())
    if a.apply_ledgers:
        original={n:(ROOT/n).read_bytes() for n in LEDGERS};changed=transformed(dict(original),current)
        for n,raw in changed.items():
            assert (ROOT/n).read_bytes()==original[n],'Concurrent owned ledger write: '+n
            (ROOT/n).write_bytes(raw)
        print('Own victory rows updated; every other status/source approval preserved.')
