"""Preserve full 97-phase native review as GIFs and complete contact sheets."""
import hashlib, json
from pathlib import Path
from PIL import Image, ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';BG=(225,224,215)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
m=json.loads((OUT/'loop_v3/render_manifest.json').read_bytes())
assert m['status']=='complete' and m['frames']==list(range(1,386,4)) and m['native_image_count']==291
receipt=json.loads((OUT/'build_v3_receipt.json').read_bytes());checks=json.loads((OUT/'saved_v3_checks.json').read_bytes())
assert m['source_sha256']==receipt['candidate']['sha256'] and checks['passed_attachment']
assert not any(r['crossings'] for r in checks['contacts']), 'Attachment or blade crossings remain; do not publish review'
boards=[];games=[];right=[]
for row in m['records']:
    board=Image.new('RGB',(1200,424),BG);draw=ImageDraw.Draw(board)
    for j,view in enumerate(m['views']):
        r=row['views'][view];p=OUT/'loop_v3'/r['image'];assert sha(p)==r['sha256']
        im=Image.open(p).convert('RGB');assert im.size==(400,400)
        board.paste(im,(j*400,24));draw.text((j*400+8,6),f'{view} | belt axe attached',fill=(20,20,20))
        if view=='game':games.append(im)
        if view=='left':right.append(im)
    boards.append(board)
edges=[round(100*(f-1)/120)*10 for f in m['frames']];durations=[b-a for a,b in zip(edges,edges[1:])]
def gif(frames,path,times):
    pal=frames[len(frames)//2].quantize(colors=128)
    frames=[i.quantize(palette=pal,dither=Image.Dither.NONE) for i in frames]
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=times,loop=0,disposal=2,optimize=True)
    with Image.open(path) as im:
        assert im.n_frames==96 and sum(im.seek(i) or im.info['duration'] for i in range(im.n_frames))==sum(times)
    assert path.stat().st_size<5*1024*1024
outputs=[]
for name,frames in [('sentinel_dig_belt_axe_r81.gif',[b.resize((960,339),Image.Resampling.LANCZOS) for b in boards[:-1]]),
                    ('sentinel_dig_game_r81.gif',games[:-1]),('sentinel_dig_axe_close_r81.gif',right[:-1])]:
    p=OUT/name;gif(frames,p,durations);outputs.append(pin(p))
# Native 40 Hz duration of 64 exported source poses is 1.6 s, recorded separately.
p=OUT/'sentinel_dig_game_speed_r81.gif'
timing=[round((i+1)*1600/96/10)*10-round(i*1600/96/10)*10 for i in range(96)]
gif(games[:-1],p,timing);outputs.append(pin(p))
pages=[];folder=OUT/'all_time_sheets';folder.mkdir(exist_ok=True)
for start in range(0,97,8):
    page=Image.new('RGB',(1200,912),BG);draw=ImageDraw.Draw(page)
    for j,board in enumerate(boards[start:start+8]):
        x,y=j%2*600,j//2*228
        draw.text((x+4,y+3),f'Frame {1+(start+j)*4} / {(start+j)*4/120:.3f}s',fill=(20,20,20))
        page.paste(board.resize((600,212),Image.Resampling.LANCZOS),(x,y+16))
    p=folder/f'all_times_{start//8+1:02}.jpg';page.save(p,quality=94);pages.append(pin(p))
before=Image.new('RGB',(960,504),BG);d=ImageDraw.Draw(before)
for j,(folder,view,label) in enumerate([('still_baseline_back','back','Before: static axe'),('still_v3','back','After: attached at free hip')]):
    im=Image.open(OUT/folder/view/'f00193.png').convert('RGB').resize((480,480),Image.Resampling.LANCZOS)
    before.paste(im,(j*480,24));d.text((j*480+10,6),label,fill=(20,20,20))
p=OUT/'before_after.png';before.save(p);outputs.append(pin(p))
(OUT/'review_media.json').write_text(json.dumps({'schema':'sentinel_belt_axe_review/1','source':receipt['candidate'],
    'render_manifest':pin(OUT/'loop_v3/render_manifest.json'),'wrapper':pin(H/'render_review.py'),
    'outputs':outputs,'overview_pages':pages,'sampled_times':97,'gif_frames':96,
    'source_duration_s':3.2,'native_game_duration_s':1.6,'author_approved':False,'installed':False},indent=2)+'\n')
print('R81_MEDIA',len(outputs),len(pages))
