"""R91b sheet: the clearance-passing 85 cm and 1.00 m fits, four views each.

Rows are sizes, columns side/quarter/front/forward draw (the R91 failing
phase, t=62/30 of the forward aim). Verifies renders against clear_sweep_r91b.json.
No pixels are repainted.
"""
import json,hashlib,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/teardrop_size_r91'
VIEWS=('side','quarter','front','forward_draw')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    receipt_path=OUT/'clear_sweep_r91b.json';r=json.loads(receipt_path.read_text())
    for name,digest in r['images'].items():assert sha(OUT/name)==digest,name
    keys=[k for k,v in r['chosen'].items() if v['passes']];size=400
    sheet=Image.new('RGB',(size*len(VIEWS),(size+36)*len(keys)),media.BG)
    for row,key in enumerate(keys):
        p=r['chosen'][key]['parameters'];size_name='85 cm' if key=='0.85' else '1.00 m' if key=='1.00' else key+' m'
        for col,view in enumerate(VIEWS):
            label=f"{size_name}, grip {round(p['slide']*100)} cm higher" if col==0 else f"{size_name} {view.replace('_',' ')}"
            tile=OUT/f"teardrop_{key.replace('.','')}_{view}_r91b.png"
            sheet.paste(media.panel(tile,label,size),(col*size,row*(size+36)))
    path=OUT/'size_options_r91b.jpg';sheet.save(path,quality=93)
    (OUT/'media_receipt_r91b.json').write_text(json.dumps(dict(source_receipt_sha256=sha(receipt_path),
        composer_sha256=sha(Path(__file__)),media_sha256={path.name:sha(path)},repainted_pixels=False,
        author_review='pending',installed=False),indent=2))
    print('R91b sheet',path,keys)
if __name__=='__main__':main()
