"""Layout native renders only; identical crops preserve actual carry placement."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path('D:/CodexArt/shcde-mameluke-design/design_r61')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
def bounds(paths):
    boxes=[Image.open(p).convert('RGBA').getbbox() for p in paths];w,h=Image.open(paths[0]).size
    return max(0,min(b[0] for b in boxes)-15),max(0,min(b[1] for b in boxes)-15),min(w,max(b[2] for b in boxes)+15),min(h,max(b[3] for b in boxes)+15)
def tile(p,box):
    im=Image.open(p).convert('RGBA').crop(box);bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im);return bg.convert('RGB')
views=('side','back')
for mode in ('stationary','riding'):
    paths={v:[O/'motion'/mode/v/f'{i:03d}.png' for i in range(0,120,3)] for v in views}
    if not all(p.exists() for pp in paths.values() for p in pp):continue
    boxes={v:bounds(paths[v]) for v in views};w=sum(boxes[v][2]-boxes[v][0] for v in views);h=max(boxes[v][3]-boxes[v][1] for v in views)
    frames=[]
    for i in range(40):
        im=Image.new('RGB',(w,h+36),(35,38,42));d=ImageDraw.Draw(im);d.text((8,7),f'{mode.title()} — lance under shield, complete shot',font=font,fill='white');px=0
        for v in views:im.paste(tile(paths[v][i],boxes[v]),(px,36));px+=boxes[v][2]-boxes[v][0]
        frames.append(im)
    frames[0].save(O/f'under_shield_{mode}.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)
    # All 40 phases are inspectable in four ten-sample sheets, including recovery.
    for k in range(4):
        sheet=Image.new('RGB',(w*5,(h+36)*2),(35,38,42))
        for j in range(10):sheet.paste(frames[10*k+j],((j%5)*w,(j//5)*(h+36)))
        sheet.save(O/f'{mode}_all_phases_{k+1}.jpg',quality=94)
proofs=[O/'proof'/f'lance_{v}.png' for v in ('game','side','back','back_close')]
if all(p.exists() for p in proofs):
    sheet=Image.new('RGB',(1024,1100),(35,38,42));d=ImageDraw.Draw(sheet)
    for j,(p,label) in enumerate(zip(proofs,('Front/game','Side','Back quarter','Under-shield detail'))):
        im=tile(p,(0,0,640,640)).resize((512,512),Image.Resampling.LANCZOS);px=(j%2)*512;py=(j//2)*550
        sheet.paste(im,(px,py));d.text((px+12,py+518),label,font=font,fill='white')
    sheet.save(O/'close_carry_views.jpg',quality=95)
pair=[O/'proof'/f'{a}_back_close.png' for a in ('lance','sabre')]
if all(p.exists() for p in pair):
    sheet=Image.new('RGB',(1024,550),(35,38,42));d=ImageDraw.Draw(sheet)
    for j,p in enumerate(pair):
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
        sheet.paste(bg.convert('RGB').resize((512,512),Image.Resampling.LANCZOS),(j*512,0))
        d.text((j*512+12,518),'Lance variant' if j==0 else 'Sabre variant — no lance',font=font,fill='white')
    sheet.save(O/'loadout_visibility.jpg',quality=95)
print('Native close-carry review layouts composed.')
