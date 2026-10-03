"""Native render sheet, without repainting model pixels."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]/'review'
OUT=ROOT/'mantle_waist_r59'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BG=(37,39,41);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23)
def panel(path,label):
    im=Image.open(path).convert('RGBA');assert im.size==(600,600)
    out=Image.new('RGB',(600,640),BG);out.paste(im,(0,40),im)
    ImageDraw.Draw(out).text((15,7),label,font=FONT,fill=(238,233,221));return out
def main():
    r=json.loads((OUT/'receipt.json').read_text());rr=json.loads((OUT/'render_receipt.json').read_text())
    assert r['candidate_sha256']==rr['candidate_sha256']
    for n,h in rr['images'].items():assert sha(OUT/n)==h
    sheet=Image.new('RGB',(1200,1280),BG)
    for i,(v,label) in enumerate((('front','Front: fixed chest clasp'),('side','Side: longer drape'),('back','Back: waist-length cape'),('game','Game camera'))):
        sheet.paste(panel(OUT/f'mantle_{v}.png',label),((i%2)*600,(i//2)*640))
    sheet.save(OUT/'mantle_four_views.jpg',quality=94)
    before=json.loads((ROOT/'mantle_r58/render_receipt.json').read_text())
    compare=Image.new('RGB',(1200,1280),BG)
    for i,(v,old,label) in enumerate((('side',True,'Before: short mantle'),('side',False,'After: longer mantle'),('back',True,'Before: short back'),('back',False,'After: waist-length back'))):
        path=(ROOT/'mantle_r58' if old else OUT)/f'mantle_{v}.png'
        if old:assert sha(path)==before['images'][path.name]
        compare.paste(panel(path,label),((i%2)*600,(i//2)*640))
    compare.save(OUT/'mantle_before_after.jpg',quality=94)
if __name__=='__main__':main()
