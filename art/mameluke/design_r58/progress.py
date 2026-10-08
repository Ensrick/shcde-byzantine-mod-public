from pathlib import Path
import json
p=Path(__file__).with_name('review_receipt.json')
if p.exists():
    r=json.loads(p.read_text());last=r['checks'][-1]
    print(f"R58: {len(r['checks'])//46}/16 complete actions; latest: {last['mode']} {last['aim']}; {len(r['frames'])}/640 renders recorded.")
else:print('R58: preparing the corrected action bank.')
