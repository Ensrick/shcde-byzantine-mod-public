"""Native review layouts, shared R61 structure; no generated subject pixels."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r62')
code=(H.parent/'design_r61/compose.py').read_text(encoding='utf-8')
assert code.count('D:/CodexArt/shcde-mameluke-design/design_r61')==1
code=code.replace('D:/CodexArt/shcde-mameluke-design/design_r61',str(O).replace('\\','/'))
code=code.replace('lance under shield, complete shot','diagonal lance under shield').replace('close_carry_views','diagonal_carry_views')
exec(compile(code,str(H/'compose.py'),'exec'),{'__file__':str(H/'compose.py'),'__name__':'mameluke_r62_layout'})
paths=[O/f'first_{v}.png' for v in ('back','side','game')]
if all(p.exists() for p in paths):
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18);sheet=Image.new('RGB',(1200,450),(35,38,42));d=ImageDraw.Draw(sheet)
    for j,p in enumerate(paths):
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
        sheet.paste(bg.convert('RGB').resize((400,400),Image.Resampling.LANCZOS),(j*400,0))
        d.text((j*400+12,412),('Back: 45-degree diagonal','Side: close to armor','Front/game')[j],font=font,fill='white')
    sheet.save(O/'first_diagonal_views.jpg',quality=95)
pair=[O.parent/'design_r61/proof/lance_back.png',O/'proof/lance_back.png']
if all(p.exists() for p in pair):
    sheet=Image.new('RGB',(1024,550),(35,38,42));font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18);d=ImageDraw.Draw(sheet)
    for j,p in enumerate(pair):
        im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(208,210,212,255));bg.alpha_composite(im)
        sheet.paste(bg.convert('RGB').resize((512,512),Image.Resampling.LANCZOS),(j*512,0))
        d.text((j*512+12,520),('Rejected upright carry','Diagonal beneath shield')[j],font=font,fill='white')
    sheet.save(O/'upright_vs_diagonal.jpg',quality=95)
