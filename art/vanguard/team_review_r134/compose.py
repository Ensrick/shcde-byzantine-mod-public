"""Same native tint preview, paired with retained R133 baseline images."""
from pathlib import Path
H=Path(__file__).resolve().parent
p=H.parent/'team_review_r133/compose.py';s=p.read_text(encoding='utf-8')
s=s.replace('H=Path(__file__).resolve().parent','H=Path('+repr(H.as_posix())+')')
s=s.replace('No darkening applied.','Team regions slightly darker; fixed painted symbols preserved.')
s=s.replace('Same neutral material, light, pose and 3D mask in every color.','Same light, pose and 3D mask in every color.')
s=s.replace('Vanguard — current team brightness, native tint formula','Vanguard — slightly darker team regions, native tint formula')
s=s.replace("print('R133 four palettes, neutral brightness unchanged')","print('R134 four palettes, copied 3D team materials slightly darker')")
exec(compile(s,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
from PIL import Image,ImageDraw,ImageFont
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
sheet=Image.new('RGB',(1360,1200),(56,53,46));d=ImageDraw.Draw(sheet)
d.text((16,10),'Current (top) / slightly darker team regions (bottom)',fill='white',font=font)
for i,name in enumerate(['red','blue','yellow','green']):
 x=i*340;d.text((x+15,46),name.title(),fill='white',font=font)
 for row,folder in enumerate([H.parent/'team_review_r133',H]):
  im=Image.open(folder/'review'/(name+'_close.png')).convert('RGBA');im=im.crop(im.getchannel('A').getbbox());im.thumbnail((320,515))
  sheet.paste(im,(x+(340-im.width)//2,92+row*550+(515-im.height)//2),im)
sheet.save(H/'review/before_after.png')
print('R134 BEFORE AFTER COMPOSED')
