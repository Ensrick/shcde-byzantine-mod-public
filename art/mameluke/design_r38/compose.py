"""Contact sheet from actual renders; private scene/recipe backup, no raw bow model."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,zipfile,hashlib
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
views=[('front_quarter','Mounted overview'),('rear_quarter','Rear: both pouches'),('left_kit','Left: matching scabbard and bow case'),('right_kit','Right: Border Rider riding quiver')]
board=Image.new('RGB',(1600,1796),'#25272d');draw=ImageDraw.Draw(board)
for i,(name,label) in enumerate(views):
    im=Image.open(out/f'{name}.png').convert('RGB');x=(i%2)*800;y=(i//2)*898
    board.paste(im,(x+(800-im.width)//2,y+48));draw.text((x+16,y+12),label,fill='white',font=font)
p=out/'mounted_kit_review.jpg';board.save(p,quality=95)
archive=out.parent/'Mameluke_Matching_Scabbard_BR_Archery_Kit_R38_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    z.write(m['candidate'],Path(m['candidate']).name)
    for f in H.iterdir():
        if f.is_file():z.write(f,'recipe/'+f.name)
    for f in out.iterdir():
        if f.is_file():z.write(f,'review/'+f.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert hashlib.sha256(z.read(Path(m['candidate']).name)).hexdigest()==m['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),
 'zip_crc_and_embedded_scene_sha256_verified':True,'native_bow_not_embedded_requires_private_source':True,
 'review_board':str(p),'review_board_sha256':sha(p),'all_prior_variants_preserved':True},indent=2));print(archive)
