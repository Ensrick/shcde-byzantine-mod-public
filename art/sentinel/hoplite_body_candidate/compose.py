from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE/'out'
FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
TITLE=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',24)
BG=(45,47,50)
def tile(path,size=(288,352)):
    im=Image.open(path).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS)
    bg=Image.new('RGB',size,BG);bg.paste(im,((size[0]-im.width)//2,0),im);return bg
def sheet(name,title,rows,labels):
    w,h=288,384;im=Image.new('RGB',(len(labels)*w,len(rows)*h+54),BG);d=ImageDraw.Draw(im);d.text((16,12),title,font=TITLE,fill='white')
    for r,row in enumerate(rows):
        for c,filename in enumerate(row):
            im.paste(tile(OUT/filename),(c*w,54+r*h));d.text((c*w+12,54+r*h+352),labels[c] if len(rows)==1 else ('Before' if r==0 else 'Hoplite body')+' / '+labels[c],font=FONT,fill='white')
    im.save(OUT/name)
def main():
    angles=['front','threequarter','side','back']
    sheet('comparison.png','Sentinel: same Hoplite body, Sentinel helmet',[[f'{kind}_{a}.png' for a in angles] for kind in ['before','after']],['Front','Three-quarter','Side','Back'])
    sheet('preview.png','Sentinel with the Hoplite body armor',[[f'after_{a}.png' for a in ['front','threequarter','back','blue']]],['Front','Three-quarter','Back','Blue team'])
    motion=[('walk',4),('run',4),('melee',5),('melee',11),('celebrate',12)]
    sheet('motion_checks.png','Armor fit: movement, axe attacks, raised arms',[[f'after_{b}_{p:02}.png' for b,p in motion]],['Walk','Run','Axe stab','Axe swing','Celebrate'])
    for block in ['walk','run']:
        frames=[]
        for p in range(16):
            im=tile(OUT/f'after_{block}_{p:02}.png',(360,440));d=ImageDraw.Draw(im);d.text((12,12),'Sentinel / '+block,font=FONT,fill='white');frames.append(im)
        frames[0].save(OUT/f'{block}.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2)
        strip=Image.new('RGB',(8*180,2*244),BG);d=ImageDraw.Draw(strip)
        for p in range(16):
            x,y=(p%8)*180,(p//8)*244
            strip.paste(tile(OUT/f'after_{block}_{p:02}.png',(180,220)),(x,y));d.text((x+8,y+220),f'{block} {p}',font=FONT,fill='white')
        strip.save(OUT/f'{block}_all_phases.png')
    if (OUT/'after_draw_front.png').exists():sheet('draw_checks.png','Sentinel: armor at full bow draw',[[f'after_draw_{a}.png' for a in angles]],['Front','Three-quarter','Side','Back'])
if __name__=='__main__':main()
