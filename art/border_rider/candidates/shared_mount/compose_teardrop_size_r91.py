"""R91 size sheet: 70 cm (R90) beside 85 cm, 1.00 m and 1.17 m (Cataphract size).

Columns are sizes, rows are quarter/front/side views from teardrop_size_r91.py.
Verifies every render against size_sweep_r91.json; labels carry the clearance
result. No pixels are repainted.
"""
import json,hashlib,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/teardrop_size_r91'
VIEWS=('quarter','front','side')
NAMES={'0.70':'70 cm (R90)','0.85':'85 cm','1.00':'1.00 m','1.17':'1.17 m (Cataphract)'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    receipt_path=OUT/'size_sweep_r91.json';r=json.loads(receipt_path.read_text())
    for name,digest in r['images'].items():assert sha(OUT/name)==digest,name
    keys=list(r['chosen']);size=400
    sheet=Image.new('RGB',(size*len(keys),(size+36)*len(VIEWS)),media.BG)
    for col,key in enumerate(keys):
        fit=r['chosen'][key];state='clear' if fit['passes'] else 'CONTACT'
        for row,view in enumerate(VIEWS):
            label=f"{NAMES[key]} - {state}" if row==0 else f"{NAMES[key]} {view}"
            tile=OUT/f"teardrop_{key.replace('.','')}_{view}.png"
            sheet.paste(media.panel(tile,label,size),(col*size,row*(size+36)))
    path=OUT/'size_options_r91.jpg';sheet.save(path,quality=93)
    (OUT/'media_receipt_r91.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt_path),
        composer_sha256=sha(Path(__file__)),media_sha256={path.name:sha(path)},repainted_pixels=False,
        author_review='pending',installed=False),indent=2))
    print('R91 size sheet',path,{k:r['chosen'][k]['passes'] for k in keys})
if __name__=='__main__':main()
