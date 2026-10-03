"""Layout verified native render pixels; no painting or generative editing."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path(__file__).resolve().parents[2]/'review/mantle_neck_r60'
BG=(37,39,41);FONT=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def panel(path,label):
    im=Image.open(path).convert('RGBA');assert im.size==(600,600)
    out=Image.new('RGB',(600,640),BG);out.paste(im,(0,40),im)
    ImageDraw.Draw(out).text((15,7),label,font=FONT,fill=(238,233,221));return out
def main():
    r=json.loads((OUT/'receipt.json').read_text());rr=json.loads((OUT/'render_receipt.json').read_text())
    assert rr['candidate_sha256']==r['candidate_sha256']
    for n,h in rr['images'].items():assert sha(OUT/n)==h,n
    sheet=Image.new('RGB',(1200,1280),BG)
    for i,(v,label) in enumerate((('front','Front: fitted neckline'),('side','Side: chest clasp retained'),('back','Back: snugger around the neck'),('game','Game camera: waist-length cape'))):
        sheet.paste(panel(OUT/f'mantle_{v}.png',label),((i%2)*600,(i//2)*640))
    sheet.save(OUT/'mantle_four_views.jpg',quality=94)
    compare=Image.new('RGB',(1200,1280),BG)
    for i,(v,kind,label) in enumerate((('back','before','Before: wide neckline'),('back','after','After: fitted neckline'),('front','before','Before: front'),('front','after','After: front'))):
        compare.paste(panel(OUT/f'neck_{kind}_{v}.png',label),((i%2)*600,(i//2)*640))
    compare.save(OUT/'neck_before_after.jpg',quality=94)
if __name__=='__main__':main()
