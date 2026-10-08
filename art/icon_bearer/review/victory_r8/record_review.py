"""Freeze the current 3D review evidence and update only owned ledger rows.

Shared documents can change in other chats. transformed() also supports a
temporary-index commit built from HEAD without capturing their edits.
"""
import argparse
import hashlib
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
    item['evidence']='R7 author changes requested; its native hanging check passes but duplicate print fails. Free/weaker-support R8/R9/R10 experiments failed self-review and are retained. PROPOSED 3D R11 preserves stable original native material/constraints/forces and ornament proxies, draws only one conforming eagle print, and adds a little coordinated chest/head/standard effort to the same synchronous two raises. Original model/fingers/grips/feet and approved appearance protected. Actual display RED/GREEN, preserved-settings checks, synchronization/floor/equipped geometry and all69 decoded phases in four views plus close-banner review retained. Author 3D verdict, sprite export, developer Cheer, install and live acceptance remain open. See art/icon_bearer/review/victory_r8/README.md and CURRENT.json.'
    source='art/icon_bearer/review/victory_r8/CURRENT.json'
    if source not in parent['sources']:parent['sources'].append(source)
    raw=files['PROJECT_WORK_ITEMS.json'];nl=b'\r\n' if b'\r\n' in raw else b'\n';at=raw.index(b'"id": "U-ICO"')
    start=raw.rfind(nl+b'    {',0,at)+len(nl);end=raw.index(nl+b'    }',at)+len(nl)+5
    part=nl.join(('    '+s).encode('utf-8') for s in json.dumps(parent,ensure_ascii=False,indent=2).splitlines())
    changed=raw[:start]+part+raw[end:];assert json.loads(changed)==data;files['PROJECT_WORK_ITEMS.json']=changed
    issues=files['ISSUES.md'];lines=issues.splitlines(keepends=True)
    n=next(i for i,l in enumerate(lines) if l.startswith(b'| I-11 |'))
    nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n'
    lines[n]=('| I-11 | Icon Bearer has no installed victory animation and developer Cheer still needs its exact-unit route. | **OPEN / PROPOSED 3D R11 (2026-10-08).** R7 author changes requested; R8/R9/R10 physics trials failed self-review. R11 stable original native material/forces, one conforming eagle print and a little more effort; same synchronized raises, fresh native cloth and full four-view/close-banner review. Goal/display RED/GREEN, grips/fingers/feet/geometry/floor checks retained. Author verdict, all-facing/mask private export, exact GM209 developer playback and game acceptance pending. No install in this round. [Review](art/icon_bearer/review/victory_r8/README.md), [current](art/icon_bearer/review/victory_r8/CURRENT.json). |').encode('utf-8')+nl
    issues=b''.join(lines);a=issues.index(board.START);b=issues.index(board.END)+len(board.END)
    if issues[b:b+1]==b'\n':b+=1
    files['ISSUES.md']=issues[:a]+board.render(data)+issues[b:]
    lines=files['WORK_LOG.md'].splitlines(keepends=True)
    work='| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Cheer R8 banner physics/effort~~ | art/icon_bearer/review/victory_r8/, own I-11/U-ICO-11 evidence | PROPOSED R11 after rejected R8/R9/R10 trials: preserved stable native banner cloth, one conforming print and more effort. Complete four-view and close-banner review; frozen R7/R8 failures and actual RED/GREEN display checks retained. Original model/grips/fingers/feet, synchronization and floor checked. Author art verdict/export/private runtime route/install remain open; no game/desktop control. |'
    matches=[i for i,l in enumerate(lines) if b'| Sol (ChatGPT Codex, Icon Bearer chat) |' in l and (b'Cheer R8 banner physics/effort' in l)]
    assert len(matches)<=1
    if matches:
        n=matches[0];nl=b'\r\n' if lines[n].endswith(b'\r\n') else b'\n';lines[n]=work.encode()+nl
    else:lines.append(work.encode()+b'\n')
    files['WORK_LOG.md']=b''.join(lines)
    raw=files['art/icon_bearer/ANIMATION_CHECKLIST.json'];check=json.loads(raw)
    row={'id':'celebrate','label':'Victory: vigorous synchronous sword and standard raises','slots':'Dedicated private victory bank; not a native Healer state',
         'status':'proposed_3d','action':current['action'],'candidate_sha256':current['candidate_sha256'],
         'scene':'LOCAL_REVIEW_ROOT/icon_bearer_victory_r11/icon_bearer_victory_r11_LOCAL.blend','review':'review/victory_r8',
         'author_words':'Requested 2026-10-08: more natural banner physics; a little bit more effortful movement. Both hands still act together. No approval yet.',
         'open':'Author 3D verdict, all eight facings/masks, exact GM209 developer Cheer route, guarded install and live acceptance.'}
    old=next((x for x in check['rows'] if x['id']=='celebrate'),None)
    if old:old.clear();old.update(row)
    else:check['rows'].append(row)
    nl='\r\n' if b'\r\n' in raw else '\n';files['art/icon_bearer/ANIMATION_CHECKLIST.json']=(json.dumps(check,ensure_ascii=False,indent=1).replace('\n',nl)+nl).encode('utf-8')
    marker='## Natural banner victory review, 2026-10-08'
    for path,text in (
        ('art/icon_bearer/ANIMATION_CHECKLIST.md','R7 banner physics received author changes requested; the first free-cloth R8 trial also failed self-review. The complete R11 correction is PROPOSED in 3D; [review](review/victory_r8/README.md), [current](review/victory_r8/CURRENT.json). Exact sword/standard peaks coincide; more effortful torso/standard movement has fresh cloth with original constraints/forces and a single conforming print. R7/R8 scenes and failure evidence remain protected. No export/install/author acceptance yet; existing other-action approvals unchanged.'),
        ('runtime/icon-bearer/VICTORY_TODO.md','More effortful synchronous sword/banner R11 is PROPOSED for 3D review: [review](../../art/icon_bearer/review/victory_r8/README.md), [current](../../art/icon_bearer/review/victory_r8/CURRENT.json). R7 hanging geometry passes, but its duplicate print fails display. R8/R9 passed the former zero-goal check but failed native hanging/display checks; R11 preserves original stable native material/constraints/forces and hides the obsolete duplicate print. Both arms remain synchronous. No sprite bank, developer playback or installation added. The absence facts above still describe the installed baseline. I-11 remains OPEN.')):
        raw=files[path];txt=raw.decode('utf-8');nl='\r\n' if '\r\n' in txt else '\n'
        if marker in txt:txt=txt[:txt.index(marker)].rstrip()
        files[path]=(txt.rstrip()+nl+nl+marker+nl+nl+text+nl).encode('utf-8')
    return files

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scene-dir',required=True);ap.add_argument('--apply-ledgers',action='store_true');a=ap.parse_args()
    p=Path(a.scene_dir);receipt=json.loads((p/'receipt.json').read_text(encoding='utf-8'));audit=json.loads((p/'audit.json').read_text(encoding='utf-8'))
    media=json.loads((HERE/'media/media_receipt.json').read_text(encoding='utf-8'))
    assert media['candidate_sha256']==receipt['candidate_sha256']==audit['candidate_sha256']
    assert hashlib.sha256((p/receipt['candidate_file']).read_bytes()).hexdigest()==receipt['candidate_sha256']
    cache=p/('blendcache_'+Path(receipt['candidate_file']).stem)
    for cloth in receipt['native_cloths']:
        assert len(cloth['cache_manifest_sha256'])==265
        for name,digest in cloth['cache_manifest_sha256'].items():
            assert hashlib.sha256((cache/name).read_bytes()).hexdigest()==digest,name
    goals=json.loads((p/'banner_goals.json').read_text(encoding='utf-8'));assert goals['result']=='PASS' and goals['scene_sha256']==receipt['candidate_sha256']
    display=json.loads((p/'banner_display.json').read_text(encoding='utf-8'));assert display['result']=='PASS' and display['scene_sha256']==receipt['candidate_sha256']
    banner=json.loads((HERE/'media/banner_media_receipt.json').read_text(encoding='utf-8'))
    assert banner['candidate_sha256']==receipt['candidate_sha256'] and banner['agent_review']!='pending'
    for proof in (media,banner):
        for name,entry in proof['files'].items():
            assert hashlib.sha256((HERE/'media'/name).read_bytes()).hexdigest()==entry['sha256'],name
    assert media['agent_review']!='pending','Review all decoded views before recording ready'
    current={'state':'PROPOSED_3D','author_review':'pending','export_authorized':False,'installed':False,
             'candidate_file':receipt['candidate_file'],'candidate_sha256':receipt['candidate_sha256'],'action':receipt['action'],
             'source_scene':receipt['source_scene'],'source_sha256':receipt['source_sha256'],
             'local_review_folder':'icon_bearer_victory_r11','body_action_frames':[85,175],'complete_review_frames':[85,220],
             'review_fps':30,'native_physics':True,'team_appearance':'Approved R96 .374/full-mask game multiply',
             'changes':{'chest_donor_strength':[.55,.78],'head_donor_strength':[.42,.48],'spine_effort_degrees':[2.5,3.5],'standard_outward_degrees':[13,15.5],'standard_foreaft_degrees':[4.5,5],'banner':'Stable original .20 soft support/material/forces preserved; obsolete binding master hidden; new native-conforming print only.'},
             'checks':audit['summary'],'banner_display_checks':display['checks'],'banner_configuration_checks':{r['object']:r['checks'] for r in goals['rows']},'open_visual_detail':media.get('open_visual_detail'),
             'next':'Author 3D review, then private eight-facing victory/mask export and exact-unit developer Cheer implementation. No native healer state7.'}
    (HERE/'CURRENT.json').write_text(json.dumps(current,indent=2),encoding='utf-8')
    for name in ('receipt.json','audit.json','contact_locations.json','pole_floor.json','sync_candidate.json','sync_final.json','banner_goals.json','banner_display.json'):
        if (p/name).exists():(HERE/name).write_bytes((p/name).read_bytes())
    if a.apply_ledgers:
        original={n:(ROOT/n).read_bytes() for n in LEDGERS};changed=transformed(dict(original),current)
        for n,raw in changed.items():
            assert (ROOT/n).read_bytes()==original[n],'Concurrent owned ledger write: '+n
            (ROOT/n).write_bytes(raw)
        print('Own victory rows updated; every other status/source approval preserved.')
