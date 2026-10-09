"""Native source and fast multi-angle media, plus an aligned R11 comparison."""
import hashlib, sys, json, os, argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[4]
src=ROOT/'art/icon_bearer/review/varangian_cut_settle_r7/package.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='c416765c5220ffdf67c3a0ce20cc63873fce763c7320679d3e65ec0843f6dcde'
parser=argparse.ArgumentParser()
parser.add_argument('--frames',required=True);parser.add_argument('--out',required=True);parser.add_argument('--baseline',required=True)
args=parser.parse_args()
argv=sys.argv
sys.argv=[str(__file__),'--frames',args.frames,'--out',args.out]
code=src.read_text().replace('cut_settled_','cut_response_')
for old,new in (("*fps/30)","*fps/(30 if label=='fast' else r['fps']))"),):
    assert code.count(old)==3,(old,code.count(old))
    code=code.replace(old,new)
try:exec(compile(code,str(__file__),'exec'),globals())
finally:sys.argv=argv
base=Path(args.baseline);out=Path(args.out);candidate=Path(args.frames)
b=json.loads((base/'render_receipt.json').read_text());c=json.loads((candidate/'render_receipt.json').read_text())
assert b['candidate_sha256']=='54f4ddfd6061cd4c763017af6a93b5299cf755d5a4358d06602df0d7cec8f1c0'
assert b['source_frames']==c['source_frames'] and b['views']==c['views']
font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/arial.ttf'),13)
for view in ('quarter','side','rear'):
    tiles=[]
    for i in range(len(c['frames'])):
        tile=Image.new('RGB',(576,400),'#222426');draw=ImageDraw.Draw(tile)
        for j,(folder,label) in enumerate(((base,'previous R11'),(candidate,'more response'))):
            im=Image.open(folder/f'{view}_{i:03}.png').convert('RGB')
            tile.paste(im.resize((288,384),Image.Resampling.LANCZOS),(j*288,0));draw.text((j*288+6,384),label,font=font,fill='white')
        tiles.append(tile)
    atlas=Image.new('RGB',(1152,500))
    for i,t in enumerate(tiles):atlas.paste(t.resize((144,100)),(i%8*144,i//8*100))
    palette=atlas.quantize(colors=96,method=Image.Quantize.MEDIANCUT)
    indexed=[t.quantize(palette=palette,dither=Image.Dither.NONE) for t in tiles]
    dest=out/f'response_compare_{view}.gif'
    indexed[0].save(dest,save_all=True,append_images=indexed[1:],loop=0,duration=dur,disposal=2,optimize=False)
    assert dest.stat().st_size<5_000_000
    with Image.open(dest) as g:
        assert g.n_frames==len(tiles)
        for i,dt in enumerate(dur):g.seek(i);assert g.info['duration']==dt
media=json.loads((out/'media_receipt.json').read_text())
game_tiles=[]
for i in range(len(c['frames'])):
    tile=Image.new('RGB',(576,400),'#222426');draw=ImageDraw.Draw(tile)
    for j,v in enumerate(('game','rear')):
        im=Image.open(candidate/f'{v}_{i:03}.png').convert('RGB')
        tile.paste(im.resize((288,384),Image.Resampling.LANCZOS),(j*288,0))
        draw.text((j*288+6,384),v,font=font,fill='white')
    game_tiles.append(tile)
atlas=Image.new('RGB',(1152,500))
for i,t in enumerate(game_tiles):atlas.paste(t.resize((144,100)),(i%8*144,i//8*100))
palette=atlas.quantize(colors=96,method=Image.Quantize.MEDIANCUT)
indexed=[t.quantize(palette=palette,dither=Image.Dither.NONE) for t in game_tiles]
dest=out/'icon_bearer_cloth_response.gif'
indexed[0].save(dest,save_all=True,append_images=indexed[1:],loop=0,duration=dur,disposal=2,optimize=False)
with Image.open(dest) as g:
    assert g.n_frames==len(game_tiles) and dest.stat().st_size<5_000_000
    for i,dt in enumerate(dur):g.seek(i);assert g.info['duration']==dt
media['files'][dest.name]={'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size}
media['files'].update({p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in out.glob('response_compare_*.gif')})
media['baseline_sha256']=b['candidate_sha256'];media['aligned_comparison']='Same production cameras, original38 source phases and identical GIF durations; R11 left, candidate right.'
join=Image.new('RGB',(864,400),'#222426');draw=ImageDraw.Draw(join)
for j,(folder,i,label) in enumerate(((base,len(b['frames'])-1,'previous actual end'),(candidate,0,'candidate start'),(candidate,len(c['frames'])-1,'candidate actual end'))):
    im=Image.open(folder/f'rear_{i:03}.png').convert('RGB')
    join.paste(im.resize((288,384),Image.Resampling.LANCZOS),(j*288,0))
    draw.text((j*288+6,384),label,font=font,fill='white')
dest=out/'cape_boundary_pair.jpg';join.save(dest,quality=96)
media['files'][dest.name]={'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size}
(out/'media_receipt.json').write_text(json.dumps(media,indent=2)+'\n')
