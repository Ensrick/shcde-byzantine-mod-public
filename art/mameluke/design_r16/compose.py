from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent/'review';bg=(37,40,46)
def load(name):
 r=Image.open(H/(name+'.png')).convert('RGBA');im=Image.new('RGB',r.size,bg);im.paste(r,mask=r.getchannel('A'));return im
def sheet(names,labels,dest):
 ims=[load(n) for n in names];s=Image.new('RGB',(sum(x.width for x in ims),max(x.height for x in ims)+45),bg);d=ImageDraw.Draw(s);x=0
 for im,label in zip(ims,labels):s.paste(im,(x,45));d.text((x+20,15),label,fill='white');x+=im.width
 s.save(H/(dest+'.jpg'),quality=96)
sheet(['after_front','after_quarter','after_side'],['Front','Quarter','Side'],'rider_angles')
sheet(['before_hand_inner','after_hand_inner'],['Before / gear hidden','After / gear hidden'],'hand_comparison')
sheet(['after_arm_front','after_arm_side','after_arm_quarter'],['Front / shield hidden','Side / shield hidden','Quarter / shield hidden'],'arm_angles')
sheet(['before_mounted','after_mounted'],['Before','After'],'mounted_comparison')
load('after_mounted').save(H/'mounted.jpg',quality=96)
load('after_shield_grip').save(H/'shield_grip.jpg',quality=96)
