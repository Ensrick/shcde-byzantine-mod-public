from pathlib import Path
import json
H=Path(__file__).resolve().parent
p=H/'review_receipt.json'
if p.exists():
    r=json.loads(p.read_text());last=r['checks'][-1]
    print(f"R59: {len(r['checks'])//46}/16 complete actions; latest {last['mode']} {last['aim']}; {len(r['frames'])}/640 frames.")
else:
    frames=list(Path('D:/CodexArt/shcde-mameluke-design/design_r59/frames').glob('*/*/*.png'))
    print(f'R59: rendering the first action; {len(frames)}/640 frames.' if frames else 'R59: rebuilding the protected shooting scene.')
