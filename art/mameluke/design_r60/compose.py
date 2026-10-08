"""Review layout only: original native-render pixels, common crops/backgrounds."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
O=Path('D:/CodexArt/shcde-mameluke-design/design_r60')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
def bounds(paths):
    boxes=[Image.open(p).convert('RGBA').getbbox() for p in paths]
    w,h=Image.open(paths[0]).size
    return (max(0,min(b[0] for b in boxes)-20),max(0,min(b[1] for b in boxes)-20),min(w,max(b[2] for b in boxes)+20),min(h,max(b[3] for b in boxes)+20))
def tile(p,box):
    im=Image.open(p).convert('RGBA').crop(box)
    bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
    return bg.convert('RGB')
views=('game','side')
if all((O/a/f'stationary_{v}.png').exists() for a in ('before','after') for v in views):
    boxes={v:bounds([O/a/f'stationary_{v}.png' for a in ('before','after')]) for v in views}
    widths={v:boxes[v][2]-boxes[v][0] for v in views};h=max(boxes[v][3]-boxes[v][1] for v in views)
    sheet=Image.new('RGB',(sum(widths.values()),2*(h+34)+40),(35,38,42));dr=ImageDraw.Draw(sheet)
    dr.text((12,8),'Bow case closer to flank — same angle and shape',font=font,fill='white')
    for row,a in enumerate(('before','after')):
        px=0
        for v in views:
            y=40+row*(h+34);sheet.paste(tile(O/a/f'stationary_{v}.png',boxes[v]),(px,y))
            dr.text((px+8,y+h+2),f'{a.title()} — {v} view',font=font,fill='white');px+=widths[v]
    sheet.save(O/'bow_case_before_after.jpg',quality=95)
for mode in ('stationary','riding'):
    paths={v:[O/'motion'/mode/v/f'{i:03d}.png' for i in range(0,120,3)] for v in views}
    if not all(p.exists() for pp in paths.values() for p in pp):continue
    boxes={v:bounds(paths[v]) for v in views};w=sum(boxes[v][2]-boxes[v][0] for v in views);h=max(boxes[v][3]-boxes[v][1] for v in views)
    frames=[]
    for i in range(40):
        im=Image.new('RGB',(w,h+40),(35,38,42));d=ImageDraw.Draw(im)
        d.text((10,8),f'{mode.title()} — complete four-second shot',font=font,fill='white')
        px=0
        for v in views:im.paste(tile(paths[v][i],boxes[v]),(px,40));px+=boxes[v][2]-boxes[v][0]
        frames.append(im)
    frames[0].save(O/f'bow_case_{mode}.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=False)
    phases=(0,6,12,18,21,27,33,39);sheet=Image.new('RGB',(w*4,(h+40)*2),(35,38,42))
    for j,i in enumerate(phases):sheet.paste(frames[i],((j%4)*w,(j//4)*(h+40)))
    sheet.save(O/f'bow_case_{mode}_phases.jpg',quality=95)
print('Native bow-case review media composed.')
