from pathlib import Path
import sys
from PIL import Image,ImageDraw
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53/secondary');out=W/'review';out.mkdir(exist_ok=True)
for view in ['quarter','side'] + (['plume_close'] if (W/'frames/plume_close').is_dir() else []):
    paths=sorted((W/'frames'/view).glob('p*.png'));assert len(paths)==64
    frames=[];comparison=[];sheet=Image.new('RGB',(2048,2240),(43,45,48));draw=ImageDraw.Draw(sheet)
    for i,path in enumerate(paths):
        im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(43,45,48,255));bg.alpha_composite(im)
        frame=bg.convert('RGB');frames.append(frame)
        oldpath=W/'baseline_frames'/view/f'p{int(path.stem[1:])%32:03d}.png'
        if oldpath.exists():
            old=Image.open(oldpath).convert('RGBA');oldbg=Image.new('RGBA',old.size,(43,45,48,255));oldbg.alpha_composite(old)
            pair=Image.new('RGB',(960,510),(43,45,48));d=ImageDraw.Draw(pair)
            pair.paste(oldbg.convert('RGB').resize((480,480),Image.Resampling.LANCZOS),(0,30))
            pair.paste(frame.resize((480,480),Image.Resampling.LANCZOS),(480,30))
            d.text((12,10),'Earlier armor-stage carry',fill='white');d.text((492,10),'R53 flexible / smoothed',fill='white');comparison.append(pair)
        x=(i%8)*256;y=(i//8)*280;sheet.paste(frame.resize((256,256),Image.Resampling.LANCZOS),(x,y+20))
        draw.text((x+8,y+4),f'{int(path.stem[1:]):03d} / {i*.05:.2f}s',fill='white')
    gif_frames=[f.resize((480,480),Image.Resampling.LANCZOS) if f.width>480 else f for f in frames]
    gif_frames[0].save(out/f'{view}_soft_r53.gif',save_all=True,append_images=gif_frames[1:],duration=50,loop=0,optimize=False)
    sheet.save(out/f'timeline_{view}.jpg',quality=93)
    if comparison:
        assert len(comparison)==64
        comparison=[f.resize((720,383),Image.Resampling.LANCZOS) for f in comparison]
        comparison[0].save(out/f'comparison_{view}.gif',save_all=True,append_images=comparison[1:],duration=50,loop=0,optimize=False)
print('Complete 3.2-second cape/plume previews composed')
