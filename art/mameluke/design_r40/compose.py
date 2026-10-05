"""Label actual side/rear renders, preserve checked proxy scene and recipes."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
board=Image.new('RGB',(1600,898),'#25272d');draw=ImageDraw.Draw(board)
for i,(name,label) in enumerate([('left_kit','Left flank: bow raised, scabbard rolled'),('rear_quarter','Rear: kit orientation')]):
    im=Image.open(out/f'{name}.png').convert('RGB');board.paste(im,(i*800,48));draw.text((i*800+16,12),label,fill='white',font=font)
dest=out/'raised_bow_scabbard_review.jpg';board.save(dest,quality=95)
archive=out.parent/'Mameluke_Raised_Bow_Corrected_Scabbard_R40_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    z.write(m['candidate'],Path(m['candidate']).name)
    for p in H.iterdir():
        if p.is_file():z.write(p,'recipe/'+p.name)
    for p in out.iterdir():
        if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert hashlib.sha256(z.read(Path(m['candidate']).name)).hexdigest()==m['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),
 'zip_crc_and_embedded_scene_sha256_verified':True,'native_bow_not_embedded_requires_private_source':True,
 'review_board':str(dest),'review_board_sha256':sha(dest),'R38_and_previous_sources_preserved':True},indent=2))
print(archive)
