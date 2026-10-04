from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent/'review';bg=(37,40,46)
def load(name):
 r=Image.open(H/(name+'.png')).convert('RGBA');im=Image.new('RGB',r.size,bg);im.paste(r,mask=r.getchannel('A'));return im
def sheet(names,labels,dest):
 ims=[load(n) for n in names];s=Image.new('RGB',(sum(x.width for x in ims),max(x.height for x in ims)+45),bg);d=ImageDraw.Draw(s);x=0
 for im,label in zip(ims,labels):s.paste(im,(x,45));d.text((x+20,15),label,fill='white');x+=im.width
 s.save(H/(dest+'.jpg'),quality=96)
sheet(['before_detail','after_detail'],['R17: team-color ornament','R18: ivory and yellow woven motifs'],'cloth_comparison')
sheet(['after_quarter','after_blue'],['Red team cloth','Blue team cloth'],'team_colors')
sheet(['after_front','after_side','after_rear'],['Front','Side','Rear'],'rider_angles')
load('after_mounted').save(H/'mounted.jpg',quality=96)
load('after_selection').save(H/'selection.jpg',quality=96)
