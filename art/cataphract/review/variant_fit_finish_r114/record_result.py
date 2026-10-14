"""Private-index owned review and exact delivery ledger insertions."""
from pathlib import Path
import json,subprocess,shutil,os
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work/delivery_record';W.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf8'))
assert read(H/'self_review.json')['status']=='SELF-REVIEWED; AUTHOR VERDICT PENDING'
assert read(H/'backup_manifest.json')['all_entries_read_back']
note=(' 2026-10-14 R114 Cataphract fit/finish PROPOSED author review: art/cataphract/review/variant_fit_finish_r114/README.md, '
      'author_report.json, fit_receipt.json, native_verification.json, complete_surface_checks.json, verification.json and self_review.json. '
      'R113 author rejects left scale cuff, floating small round, bright Black and mismatched/desaturated gilding; accepts other7 team settings and scale-body finish only, '
      'requests White gold-pattern exception for Yellow (author_partial_verdict.json). Fit134inner/202outer original cuff vertices; exact whole hand/UV/topology/deform weights and original action/rig/cloth retained. '
      'Round board/rim on native forearm mount with actual palm-channel grip and leather band; unsuitable old grip retained hidden.25 full-rest phases: outer cuff max6.03mm, mount1.20e-7; '
      'seven equipped phases against35 actual body/horse/armor/cloth targets clear, actual grip within3.52mm. Dedicated Black native team-depth23shield/currentactor banks; '
      '14 Yellow fixed-gold shader branches now White, including textured Chi Rho, while blue star/alpha/UV/source art retained. Gilded lamellar mask strengthened; gold helmet calibrated, '
      'accepted scale finish and regular steel retained. All15 finished static/complete36-phase decoded-rest sheets actually inspected; source/candidate/raw/failure evidence privately backed up and read back. '
      'New author verdict, other action/loadout/drop transfer, conditional owner-color atlas routing, sprites/install/game acceptance remain OPEN. No source overwrite, runtime, recruitment-pool or deployment change.')
data=read(R/'PROJECT_WORK_ITEMS.json');parent=next(x for x in data['deliverables']if x['id']=='U-CAT')
versions=[data]+[json.loads(subprocess.check_output(['git','show',v+':PROJECT_WORK_ITEMS.json'],cwd=R).decode('utf8'))for v in ['HEAD','']];repl=[]
targets=[(parent,'current_parts')]+[(x,'evidence')for x in parent['items']if x['id']in['U-CAT-01','U-CAT-03']]
for obj,key in targets:
 old=obj[key];assert note not in old
 for d in versions:
  p=next(x for x in d['deliverables']if x['id']=='U-CAT');item=p if obj is parent else next(x for x in p['items']if x['id']==obj['id']);assert item[key]==old,('Owned JSON changed; inspect shared versions',obj['id'])
 obj[key]=old+note;repl.append([json.dumps(old,ensure_ascii=False),json.dumps(obj[key],ensure_ascii=False)])
snapshot=W/'board_snapshot';(snapshot/'tools').mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'tools/project_work_items.py',snapshot/'tools/project_work_items.py');(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');shutil.copyfile(R/'ISSUES.md',snapshot/'ISSUES.md')
for p in data['deliverables']:
 for ref in p['sources']:
  src=R/ref;dst=snapshot/ref;dst.parent.mkdir(parents=True,exist_ok=True)
  if src.is_dir():dst.mkdir(parents=True,exist_ok=True)
  else:shutil.copyfile(src,dst)
checks=[]
for args in [['--render'],[]]:
 p=subprocess.run(['py','-3','-X','utf8',str(snapshot/'tools/project_work_items.py'),*args],cwd=R,capture_output=True,text=True,encoding='utf8');assert p.returncode==0,p.stdout+p.stderr;checks.append(p.stdout.strip())
old=(R/'ISSUES.md').read_text(encoding='utf8');rendered=(snapshot/'ISSUES.md').read_text(encoding='utf8');versions=[old]+[subprocess.check_output(['git','show',v+':ISSUES.md'],cwd=R).decode('utf8')for v in ['HEAD','']];issues=[]
for prefix,index in [('| U-CAT |',5),('| U-CAT-01 -',3),('| U-CAT-03 -',3)]:
 before=next(x for x in old.splitlines()if x.startswith(prefix));assert note in next(x for x in rendered.splitlines()if x.startswith(prefix));rows=[next(x for x in t.splitlines()if x.startswith(prefix))for t in versions]
 if len(set(rows))!=1:
  anchor=os.path.commonprefix(rows).rstrip();assert len(anchor)>len(prefix)+40 and all(t.count(anchor)==1 for t in versions);issues.append([anchor,anchor+note+' '])
 else:
  cells=before.split('|');cells[index]=cells[index].rstrip()+note+' ';issues.append([before,'|'.join(cells)])
(H/'delivery_board_checks.json').write_text(json.dumps({'official_isolated_render_and_validation':checks,'owned_rows':['U-CAT','U-CAT-01','U-CAT-03'],'statuses_and_foreign_evidence_preserved':True},indent=2)+'\n')
claim=next(x for x in(R/'WORK_LOG.md').read_text(encoding='utf8').splitlines()if x.startswith('2026-10-14 Codex CLAIM Cataphract R114'))
approval='| R113 specified static fit/finish faults | FAILED specified3D review2026-10-14; partial color/scale approval retained | art/cataphract/review/variant_fit_finish_r114/author_report.json; author_partial_verdict.json | Left cuff/round attachment/Black/Yellow exception/gilded helmet and lamellar rejected or changed; other7 team settings and scale-body finish accepted | Does not withdraw unrelated native actions or imply a live-game failure |\n| R114 cuff/round and conditional palette/gilding | PROPOSED native author review2026-10-14 | art/cataphract/review/variant_fit_finish_r114/README.md; native_verification.json; verification.json; self_review.json | Exact hand/UV/weights/actions protected; source-matched closeups, full native rest and all23 palettes inspected; verified native/raw backup | Author verdict, other actions/variants/owner-color banks/sprites/install/game remain separate |'
spec={'whole':[p.relative_to(R).as_posix()for p in H.iterdir()if p.is_file()],'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':repl},{'path':'ISSUES.md','after':None,'text':'','replace':issues},{'path':'WORK_LOG.md','after':None,'text':claim},{'path':'WORK_LOG.md','after':None,'text':'2026-10-14 Codex Cataphract R114 RESULT / claim released:'+note},{'path':'art/cataphract/APPROVALS.md','after':None,'text':approval}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(W/'message.txt').write_text('art(cataphract): fit scale left cuff and round shield, calibrate finishes\n\nPreserve the approved whole hand, UVs, skin weights, native action and secondary\nmotion. Fit only existing distal cuff vertices and add actual forearm/palm\nround-shield supports. Verify saved native and whole-rest equipped surfaces.\nPrepare native Black-only depth and fourteen Yellow white-art shader variants,\npreserving fixed non-gold detail and all original sources. Retain accepted scale\ngold and steel; strengthen lamellar gilding and calibrate the gold helmet.\nInspect complete static palettes and decoded full native rest; retain failures\nand verified private source/raw backup. Record specific author rejection and\npartial prior approval separately from the new proposal. No runtime/install.\n\nAgent: Codex\n',encoding='utf8')
p=subprocess.run(['py','-3','-X','utf8',str(R/'tools/git/rowcommit.py'),str(R),str(W/'spec.json'),str(W/'message.txt')],cwd=R,capture_output=True,text=True,encoding='utf8');(W/'last_stdout.txt').write_text(p.stdout);(W/'last_stderr.txt').write_text(p.stderr);assert p.returncode==0,p.stdout+p.stderr;print(p.stdout.strip())
