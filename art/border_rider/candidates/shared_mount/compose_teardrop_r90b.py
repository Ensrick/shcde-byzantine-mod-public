"""R90b gallery: R90's eight good tiles plus the re-rendered Chi-Rho tile.

Verifies every R90 tile against fit_probe.json, the R90b tiles against their
receipt, and that the R90b control tile matches R90's chevrons_white.png, so
the replacement shares R90's pose, lights and camera. No pixels are repainted.
"""
import json,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import compose_shoot_shield_close_r61 as media
OUT=HERE.parents[1]/'review/teardrop_option_r90'
PATTERNS=('chevrons_white','chevrons_gold','diagonal_white','diagonal_gold','chi_rho_gold',
          'cross_bs_gold','four_discs_gold','crescent_star','flower_border')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rgba(path):return np.asarray(Image.open(path).convert('RGBA'),dtype=np.int16)
def main():
    probe=json.loads((OUT/'fit_probe.json').read_text())
    for name in PATTERNS:assert sha(OUT/(name+'.png'))==probe['images'][name+'.png'],name
    fix_path=OUT/'chi_tile_r90b_receipt.json';fix=json.loads(fix_path.read_text())
    for name,digest in fix['images'].items():assert sha(OUT/name)==digest,name
    old,new=rgba(OUT/'chevrons_white.png'),rgba(OUT/'chevrons_white_r90b.png')
    delta=np.abs(old-new);control=dict(max_channel_delta=int(delta.max()),
        mean_channel_delta=float(delta.mean()),pixels_over_8=int((delta.max(axis=2)>8).sum()))
    assert control['pixels_over_8']<=0.002*old.shape[0]*old.shape[1],control
    # The shield face must be present: the broken tile and the fix differ in the shield region.
    broken,fixed=rgba(OUT/'chi_rho_gold.png'),rgba(OUT/'chi_rho_gold_r90b.png')
    changed=int((np.abs(broken-fixed).max(axis=2)>32).sum());assert changed>2000,changed
    gallery=Image.new('RGB',(960,1068),media.BG)
    for i,name in enumerate(PATTERNS):
        tile=OUT/((name+'_r90b' if name=='chi_rho_gold' else name)+'.png')
        gallery.paste(media.panel(tile,name.replace('_',' '),320),((i%3)*320,(i//3)*356))
    gpath=OUT/'pattern_gallery_r90b.jpg';gallery.save(gpath,quality=95)
    (OUT/'media_receipt_r90b.json').write_text(json.dumps(dict(
        source_receipts={'fit_probe.json':sha(OUT/'fit_probe.json'),fix_path.name:sha(fix_path)},
        composer_sha256=sha(Path(__file__)),supersedes='pattern_gallery.jpg',
        control_vs_r90=control,chi_tile_changed_pixels=changed,
        media_sha256={gpath.name:sha(gpath)},repainted_pixels=False,new_motion=False,
        author_review='pending',installed=False),indent=2))
    print('R90b gallery verified',control,changed)
if __name__=='__main__':main()
