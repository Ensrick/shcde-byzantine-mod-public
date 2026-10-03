"""Layout native mantle renders; never alter model pixels or generate art."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/mantle_r58'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BG=(37,39,41);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)

def panel(name,label):
    im=Image.open(OUT/name).convert('RGBA');assert im.size==(600,600)
    out=Image.new('RGB',(600,640),BG);out.paste(im,(0,40),im)
    ImageDraw.Draw(out).text((15,7),label,font=FONT,fill=(238,233,221))
    return out

def main():
    r=json.loads((OUT/'receipt.json').read_text());render=json.loads((OUT/'render_receipt.json').read_text())
    assert render['candidate_sha256']==r['candidate_sha256']
    for n,h in render['images'].items():assert sha(OUT/n)==h,n
    sheet=Image.new('RGB',(1200,1280),BG)
    for i,(v,label) in enumerate((('front','Front: chest clasp'),('side','Side: shoulder drape'),('back','Back: short cape'),('game','Game camera'))):
        sheet.paste(panel(f'mantle_{v}.png',label),((i%2)*600,(i//2)*640))
    sheet.save(OUT/'mantle_four_views.jpg',quality=94)
    compare=Image.new('RGB',(1200,1280),BG)
    for i,(v,kind,label) in enumerate((('front','before','Front before'),('front','mantle','Front with mantle'),('back','before','Back before'),('back','mantle','Back with mantle'))):
        compare.paste(panel(f'{kind}_{v}.png',label),((i%2)*600,(i//2)*640))
    compare.save(OUT/'mantle_before_after.jpg',quality=94)
    print('Native mantle review sheets written')

if __name__=='__main__':main()
