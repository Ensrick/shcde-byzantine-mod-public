"""Matched review cameras; compose rendered frames without repainting assets."""
from pathlib import Path
from PIL import Image,ImageDraw
P=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50')
W=P.parent/'quiet_cloak_r51'
for view in ['cloth','side']:
    frames=[]
    for i in range(32):
        panel=Image.new('RGB',(960,510),(43,45,48));draw=ImageDraw.Draw(panel)
        for j,(root,label) in enumerate([(P,'Before — R50'),(W,'Quieter cloak / slower plume — R51')]):
            img=Image.open(root/'frames'/view/f'p{i:02d}.png').convert('RGBA').resize((480,480),Image.Resampling.LANCZOS)
            bg=Image.new('RGBA',img.size,(43,45,48,255));bg.alpha_composite(img)
            panel.paste(bg.convert('RGB'),(j*480,30));draw.text((j*480+10,9),label,fill='white')
        frames.append(panel)
    frames[0].save(W/'review'/f'comparison_{view}.gif',save_all=True,append_images=frames[1:],duration=[20,30]*16,loop=0,optimize=False)
print('Matched full-cycle cloth and side comparison GIFs complete')
plume_paths=sorted((W/'frames/plume').glob('p*.png'))
if plume_paths:
    assert len(plume_paths)==32
    frames=[]
    sheet=Image.new('RGB',(2048,1120),(43,45,48));draw=ImageDraw.Draw(sheet)
    for i,path in enumerate(plume_paths):
        image=Image.open(path).convert('RGBA');bg=Image.new('RGBA',image.size,(43,45,48,255));bg.alpha_composite(image)
        frame=bg.convert('RGB');frames.append(frame)
        x=(i%8)*256;y=(i//8)*280
        sheet.paste(frame.resize((256,256),Image.Resampling.LANCZOS),(x,y+20));draw.text((x+8,y+4),f'{i:02d}',fill='white')
    frames[0].save(W/'review/plume_close.gif',save_all=True,append_images=frames[1:],duration=[20,30]*16,loop=0,optimize=False)
    sheet.save(W/'review/timeline_plume.jpg',quality=93)
    print('Complete fixed-camera plume close-up composed')
