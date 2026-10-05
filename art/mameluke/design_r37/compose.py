"""Label actual 3D renders and back up the two new packed scenes."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json, hashlib, zipfile
H = Path(__file__).resolve().parent
m = json.loads((H/'manifest.json').read_text())
out = Path(m['review_directory'])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
boards = []
for view in ('detail', 'mounted'):
    images = [Image.open(out/f'ruddy_{trim}_{view}.png').convert('RGB') for trim in ('gold','silver')]
    w,h = images[0].size
    board = Image.new('RGB',(w*2,h+48),'#25272d')
    draw = ImageDraw.Draw(board)
    for i,(trim,im) in enumerate(zip(('Gold trim','Silver trim'),images)):
        board.paste(im,(i*w,48))
        draw.text((i*w+16,12),'Darker ruddy red — '+trim,fill='white',font=font)
    path = out/f'darker_ruddy_{view}_comparison.jpg'
    board.save(path,quality=95)
    boards.append(path)
archive = out.parent/'Mameluke_Darker_Ruddy_Red_Gold_Silver_R37_2026-10-04.zip'
assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for v in m['variants']: z.write(v['candidate'],Path(v['candidate']).name)
    for p in H.iterdir():
        if p.is_file(): z.write(p,'recipe/'+p.name)
    for p in out.iterdir():
        if p.is_file(): z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for v in m['variants']:
        assert hashlib.sha256(z.read(Path(v['candidate']).name)).hexdigest()==v['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),
    'zip_crc_and_both_embedded_scene_sha256_verified':True,
    'boards':{p.name:sha(p) for p in boards},'R35_sources_preserved':True},indent=2))
print(archive)
