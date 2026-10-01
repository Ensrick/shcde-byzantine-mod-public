"""Matched R14 bow-facing stills and updated R13-style eight-view playback."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compose_rest_all_angles_r13 as compose
OUT=HERE.parents[1]/'review'/'bow_inward_r14'
REPO=OUT.parents[3]
BG=(54,57,62,255)
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
proof=json.loads((OUT/'proof_manifest.json').read_text())
for rel,sha in proof['source_sha256'].items():assert hashlib.sha256((REPO/rel).read_bytes()).hexdigest()==sha,rel
views=['front','left','front_left','back_left']
sheet=Image.new('RGBA',(2560,1368),BG)
for row,prefix in enumerate(('before','after')):
    for col,view in enumerate(views):
        tile=Image.new('RGBA',(640,684),BG)
        tile.alpha_composite(Image.open(OUT/f'{prefix}_{view}.png').convert('RGBA'))
        ImageDraw.Draw(tile).text((12,648),f'{prefix.capitalize()} — {view.replace("_"," ")}',fill='white',font=FONT)
        sheet.alpha_composite(tile,(col*640,row*684))
sheet.convert('RGB').save(OUT/'before_after.jpg',quality=95)
sheet.crop((0,684,2560,1368)).convert('RGB').save(OUT/'four_angles.jpg',quality=95)
sheet.crop((0,0,1280,1368)).convert('RGB').save(OUT/'front_side_comparison.jpg',quality=95)
if (OUT/'all_manifest.json').is_file():
    report=json.loads((OUT/'all_manifest.json').read_text())
    assert report['source_sha256']==proof['source_sha256'],'Proof differs from final loop'
    assert report['roll_deg']==proof['roll_deg']
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    compose.ROOT=OUT;compose.REPO=REPO;compose.main()
    checks=json.loads((OUT/'package_check.json').read_text())
    checks['compositor_sha256']={str(p.relative_to(REPO)):hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in (Path(__file__),Path(compose.__file__))}
    (OUT/'package_check.json').write_text(json.dumps(checks,indent=2))
print('R14 proof:',OUT/'front_side_comparison.jpg')
