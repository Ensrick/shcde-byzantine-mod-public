"""Label native shield renders without generating or repainting artwork."""
import json,hashlib,sys
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/teardrop_option_r90'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    source=OUT/'fit_probe.json';r=json.loads(source.read_text())
    assert all(not x['failures'] for x in r['checks'])
    assert r['protected_geometry_preserved'] and r['protected_materials_preserved']
    for name,digest in r['images'].items():assert sha(OUT/name)==digest,name
    views=Image.new('RGB',(1152,420),media.BG)
    for i,name in enumerate(('front','side','quarter')):
        views.paste(media.panel(OUT/f'chi_rho_{name}.png',name,384),(i*384,0))
    vpath=OUT/'fitting_views.jpg';views.save(vpath,quality=95)
    patterns=('chevrons_white','chevrons_gold','diagonal_white','diagonal_gold','chi_rho_gold',
              'cross_bs_gold','four_discs_gold','crescent_star','flower_border')
    # Catalog's last accepted design uses a white flower border.
    if not (OUT/'flower_border.png').exists():
        patterns=patterns[:-1]+('flower_border_white',)
    gallery=Image.new('RGB',(960,1068),media.BG)
    for i,name in enumerate(patterns):
        gallery.paste(media.panel(OUT/(name+'.png'),name.replace('_',' '),320),((i%3)*320,(i//3)*356))
    gpath=OUT/'pattern_gallery.jpg';gallery.save(gpath,quality=95)
    (OUT/'media_receipt.json').write_text(json.dumps(dict(source_receipt_sha256=sha(source),
        composer_sha256=sha(Path(__file__)),media_sha256={p.name:sha(p) for p in (vpath,gpath)},
        repainted_pixels=False,new_motion=False,author_review='pending',installed=False),indent=2))
    print('R90 fitting views and native pattern gallery verified')
if __name__=='__main__':main()
