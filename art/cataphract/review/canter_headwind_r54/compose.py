"""Compose R54 review GIFs and timestamped timelines (same layout as R53 compose.py)."""
from pathlib import Path
from PIL import Image,ImageDraw
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54');out=W/'review';out.mkdir(exist_ok=True)
for view in [v for v in ['side','quarter','rear','plume_close'] if (W/'frames'/v).is_dir()]:
    paths=sorted((W/'frames'/view).glob('p*.png'));assert len(paths)==64,(view,len(paths))
    frames=[];sheet=Image.new('RGB',(2048,2240),(43,45,48));draw=ImageDraw.Draw(sheet)
    for i,path in enumerate(paths):
        im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(43,45,48,255));bg.alpha_composite(im)
        frame=bg.convert('RGB');frames.append(frame)
        x=(i%8)*256;y=(i//8)*280;sheet.paste(frame.resize((256,256),Image.Resampling.LANCZOS),(x,y+20))
        draw.text((x+8,y+4),f'{int(path.stem[1:]):03d} / {i*.05:.2f}s',fill='white')
    gif=[f.resize((480,480),Image.Resampling.LANCZOS) if f.width>480 else f for f in frames]
    gif[0].save(out/f'{view}_headwind_r54.gif',save_all=True,append_images=gif[1:],duration=50,loop=0,optimize=False)
    sheet.save(out/f'timeline_{view}.jpg',quality=93)
print('R54 review GIFs and timelines composed')
