"""Record actual owned progress without sweeping concurrent delivery-board edits."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--dig-plan',type=Path,required=True);ap.add_argument('--triangle-plan',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def count(plan):
 n=0
 for g in plan['groups']:
  for p in plan['patterns']:
   f=Path(plan['output'])/'frames'/p['key']/g['name']/'frames.json'
   if f.exists():
    rec=read(f)
    assert rec['source']==g and len(rec['frames'])==8*len(g['samples'])
    assert read(f.parent/'clipping.json')==[];n+=1
 return n
dig,tri=map(read,[a.dig_plan,a.triangle_plan]);nd,nt=count(dig),count(tri)
status=read(H.parent/'game_ready_r137/STATUS.json')
status.update(state='R135 COMPLETE / CURRENT DIG AND TRIANGLE EXPORT ACTIVE; NOT INSTALLED',finishedR135Banks=108,
 R135Session=None,R135ControllerPID=None,digExportStarted=True,finishedDigBanks=nd,expectedDigBanks=9,finishedTriangleBanks=nt,expectedTriangleBanks=117,
 serializedDigQueue='R138 bounded controller: at most2 own Blender children,8GiB initial/10GiB retry cap and3GiB remaining commit watchdog. CPU finishers overlap rendering. No automatic install.',
 nativeFacingPreflight='Actual corrected receiving-source RED/GREEN120 complete poses PASS; actions unchanged.',
 availableResources={'meaning':'Author closed SHCDE; no desktop/game/foreign process mutation. Actual bounded child receipts retained.'},
 currentDelivery='art/vanguard/game_ready_r138/DELIVERY.md',digQueuePID=None,promotionReady=False,gameWrites=False)
(H.parent/'game_ready_r137/STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
evidence={'schema':'vanguard-r138-export-checkpoint/1','R135CompleteBanks':108,'digCompleteBanks':nd,'triangleCompleteBanks':nt,
 'nativeFacing':read(Path(dig['output'])/'native_facing.json'),'installed':False,'authorGameAcceptance':'pending'}
raw=json.dumps(evidence,indent=2).replace(str(R).replace('\\','\\\\'),'REPO').replace(R.as_posix(),'REPO')
receipt=H/'evidence/export_checkpoint.json';receipt.write_text(raw+'\n')
head=subprocess.check_output(['git','show','HEAD:PROJECT_WORK_ITEMS.json'],cwd=R).decode();work=(R/'PROJECT_WORK_ITEMS.json').read_text()
index=subprocess.check_output(['git','show',':PROJECT_WORK_ITEMS.json'],cwd=R).decode()
hd,wd=map(json.loads,[head,work]);hu=next(x for x in hd['deliverables'] if x['id']=='U-VAN');wu=next(x for x in wd['deliverables'] if x['id']=='U-VAN')
note=f" R138 current checkpoint:108 original appearance banks complete;{nd}/9 approved receiving dig banks and{nt}/117 triangular banks finished. Actual native facing120-pose RED/GREEN PASS. Import/optional preview-Ground failures preserved and corrected without source changes. Author closed game; bounded export active. Current18-bank .66 candidate carries Sentinel R80 and sound quarantine; no install or game acceptance. See art/vanguard/game_ready_r138/evidence/export_checkpoint.json and DELIVERY.md."
rows=[]
for id in ['U-VAN-03','U-VAN-12','U-VAN-14']:
 before=next(x for x in hu['items'] if x['id']==id)['evidence'];assert next(x for x in wu['items'] if x['id']==id)['evidence']==before,('Owned evidence changed concurrently',id)
 old=json.dumps(before,ensure_ascii=False);assert all(s.count(old)==1 for s in [head,index,work]),('Exact row anchor differs',id)
 rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[old,json.dumps(before+note,ensure_ascii=False)]]})
spec={'whole':['art/vanguard/game_ready_r137/STATUS.json','art/vanguard/game_ready_r138/evidence/export_checkpoint.json'],'rows':rows}
a.out.mkdir(parents=True,exist_ok=False);(a.out/'spec.json').write_text(json.dumps(spec,indent=2)+'\n')
(a.out/'message.txt').write_text('Record actual current Vanguard export checkpoint\n\nAgent: Sol (ChatGPT Codex)\n')
subprocess.run([sys.executable,'-X','utf8',str(R/'tools/git/rowcommit.py'),str(R),str(a.out/'spec.json'),str(a.out/'message.txt')],cwd=R,check=True)
print('Committed owned checkpoint; render/validate delivery board separately.')
