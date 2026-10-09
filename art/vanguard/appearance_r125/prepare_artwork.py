"""Reuse the project's existing code-native paint, never paint sprite masks."""
import json,hashlib,shutil
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[3]
O=Path('C:/CodexArtReviews/vanguard-r125');A=O/'artwork';A.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records=[]
geometry=O/'motif_geometry.json'
if not geometry.exists():geometry=Path(__file__).resolve().parent/'motif_geometry.json'
for row in json.loads(geometry.read_text()):
    # Project accepted donor paint triangles at fourfold resolution. Geometry
    # and its complete donor-board margins are retained in motif_geometry.json.
    im=Image.new('RGBA',(2048,4096));draw=ImageDraw.Draw(im)
    color=(241,190,106,255) if row['paint_color']=='gold' else (236,235,220,255)
    for poly in row['polygons']:draw.polygon([(u*2047,(1-v)*4095) for u,v in poly],fill=color)
    p=A/(row['key']+'.png');im.resize((512,1024),Image.Resampling.LANCZOS).save(p)
    records.append({'key':row['key'],'path':str(p),'sha256':sha(p),'source':row['source'],'source_sha256':row['source_sha256'],'method':'Original accepted paint polygons projected against full donor board bounds; no sprite modification'})
extras={
 'crescent_star':R/'art/cataphract/review/hoplite_teardrop_r38/artwork/crescent_star.png',
 'flower_border':R/'art/cataphract/review/white_flower_r39/artwork/flower_border_white.png',
 'tetragrammatic_cross':R/'art/sentinel/review/shields_finish_r63/artwork/tetragrammatic_cross.png',
 'four_discs_cross':R/'art/sentinel/review/shields_finish_r63/artwork/four_discs_cross.png',
 'scalloped_star':R/'art/cataphract/review/hoplite_teardrop_r38/artwork/scalloped_star.png',
 'diamond_ring':R/'art/sentinel/review/shields_finish_r63/artwork/diamond_ring.png',
}
for key,source in extras.items():
    assert source.exists(),source
    original=Image.open(source)
    if original.mode=='L':
        im=Image.new('RGBA',original.size,(236,235,220,0));im.putalpha(original)
    else:im=original.convert('RGBA')
    # Retain original artwork; the shader maps it onto the actual 3D board.
    p=A/(key+'.png');im.save(p)
    records.append({'key':key,'path':str(p),'sha256':sha(p),'source':str(source),'source_sha256':sha(source),'method':'Existing project paint artwork, original alpha retained; mapped in 3D'})
# Chi-Rho uses a shader-keyed author image, not paint triangles or an old
# UV-island mask. Preserve the original PNG exactly and key it in 3D.
chi=json.loads((R/'art/hoplite/shield_icon_candidate/round2/manifest.json').read_text())
source=Path(chi['icon'])
if not source.exists():source=Path(__file__).resolve().parent/'artwork/chi_rho_original.png'
assert sha(source)==chi['icon_sha256']
p=A/'chi_rho_original.png';shutil.copy2(source,p)
records=[r for r in records if r['key']!='chi_rho_gold']
for key in ['chi_rho_gold','chi_rho']:
    records.append({'key':key,'path':str(p),'sha256':sha(p),'source':str(source),'source_sha256':sha(source),'shader_key':'chi_rho_red_background','white_paint':key=='chi_rho','method':'Original author PNG byte-exact; original shader background key, equal physical X/Z scale. White option is a 3D material color, not edited raster.'})
(O/'artwork_manifest.json').write_text(json.dumps(records,indent=2)+'\n')
print('Prepared',len(records),'paint motifs; original sources unchanged.')
