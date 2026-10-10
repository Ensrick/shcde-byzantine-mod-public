"""Record explicit banks only after the reviewer actually opened their pixels."""
from pathlib import Path
import sys,json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];action,view,*numbers=sys.argv[1:];O=R/'art/varangian/review/sword_adjustment_idles_r2'/action;P=H/'INSPECTION_PROGRESS.json';data=json.loads(P.read_text(encoding='utf-8'));early=json.loads((O/'inspection_banks/receipt.json').read_text(encoding='utf-8'));opened=data[action]['opened_banks'][view]
for number in map(int,numbers):
 key=f'{view}_bank_{number:02d}.jpg';assert early[key]['candidate_sha256']==data[action]['candidate_sha256'];assert hashlib.sha256((O/'inspection_banks'/key).read_bytes()).hexdigest()==early[key]['sha256'];opened.append(number) if number not in opened else None
opened.sort();P.write_text(json.dumps(data,indent=2),encoding='utf-8');print('ACTUALLY_OPENED',action,view,opened)
