"""Matched previous/new static finish pixels; no closer-start or motion claim."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent;R=H.parents[3];V=R/'art/hoplite/review/dig_pose_r32';OLD=R/'art/hoplite/review/dig_pose_r31/finish'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'sha256':sha(p)}
def font(n):return ImageFont.truetype('C:/Windows/Fonts/arial.ttf',n)
raw=H/'out/finish_review_final_cpu/render_manifest.json';receipt=json.loads(raw.read_text(encoding='utf-8'))
assert receipt['source_sha256']==sha(H/'out/closer_finish.blend')
assert receipt['static_case_sha256']==sha(H/'case.json')
new={}
for view,row in receipt['records'][0]['views'].items():
    p=H/'out/finish_review_final_cpu'/row['image'];assert sha(p)==row['sha256']
    dst=V/'finish'/view/'f00001.png';dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst);new[view]=dst
def board(name,views,labels):
    im=Image.new('RGB',(960,1116),'#edeae4');d=ImageDraw.Draw(im)
    d.text((18,13),'Digging spot closer to the hips · static finish',font=font(23),fill='#292824')
    for x,label in enumerate(['Previous spot','Closer spot · same grips']):d.text((x*480+18,48),label,font=font(20),fill='#292824')
    for y,(view,label) in enumerate(zip(views,labels)):
        top=94+y*508
        for x,p in enumerate([OLD/view/'f00001.png',new[view]]):
            with Image.open(p) as src:im.paste(src.convert('RGB'),(x*480,top))
        d.text((18,top+484),label,font=font(16),fill='#292824')
    out=V/name;im.save(out);return rec(out)
boards=[board('closer_finish_before_after_side_oblique.png',['right','front34'],['Side · shield hidden for arm review','Oblique · equipped']),board('closer_finish_before_after_left_game.png',['left','game'],['Opposite side · equipped','Raised game-view angle · equipped'])]
m={'schema':'hoplite_closer_finish_review_r32/1','scope':'ONE static closer finish. R31 starting hold retained; no closer-start, connecting motion, complete action or author approval.',
    'native_finish':rec(H/'out/closer_finish.blend'),'native_images':[rec(p) for p in new.values()],
    'old_images':[rec(OLD/view/'f00001.png') for view in new],'boards':boards,'render_manifest':rec(raw),
    'inward_horizontal_translation_m':.15,'right_shield_hidden_diagnostic':True,'preview_only_soil':True,'author_approved':False,'installed':False}
(V/'composite_manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8',newline='\n')
print('R32_FINISH_BOARDS',json.dumps(boards))
