"""Apply the inspected native Gamma-space shader and palette to neutral renders."""
import hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
DEST=Path('D:/CodexArtReviews/sentinel_team_depth_r65')
RAW=DEST/'raw';OUT=DEST/'teams';OUT.mkdir(parents=True,exist_ok=True)
palette_source=ROOT.parent/'ranger-sprite-prototype/output/team-color-audit/native-palette.json'
palette=json.loads(palette_source.read_text(encoding='utf-8'))
rgb={c['index']:c['rgb'] for c in palette['colours']}
TEAMS=['Red','Blue','Orange','Yellow','Purple','Black','Cyan','Green']
LABELS=['Chi-Rho','Flower / border','Crescent / star','Cross / four Bs','Cross / four discs','Eight-point star','Diamond ring']
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
design_font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
checks=[]
for source in sorted(RAW.glob('*_neutral.png')):
    stem=source.name.removesuffix('_neutral.png')
    image=np.asarray(Image.open(source).convert('RGBA'))
    mask_file=RAW/(stem+'_mask.png')
    rawmask=np.asarray(Image.open(mask_file).convert('RGBA'))
    assert np.array_equal(image[:,:,3],rawmask[:,:,3]), (stem,'mask silhouette differs')
    mask=rawmask[:,:,0:1].astype(float)/255
    assert (mask>.5).sum()>100,(stem,'empty tint mask')
    for index,label in enumerate(TEAMS,1):
        result=image.copy()
        result[:,:,:3]=np.rint(image[:,:,:3]*(1-mask+mask*np.array(rgb[index]))).astype('uint8')
        assert np.array_equal(result[:,:,3],image[:,:,3])
        zero=mask[:,:,0]==0
        assert np.array_equal(result[:,:,:3][zero],image[:,:,:3][zero])
        path=OUT/f'{stem}_{index}.png';Image.fromarray(result).save(path)
        checks.append({'key':stem,'team':index,'alpha_exact':True,'zero_mask_rgb_exact':True,'sha256':sha(path)})

def figure_sheet(view,number,filename):
    cw,ch=240,375
    canvas=Image.new('RGB',(4*cw,2*ch+52),(37,40,46));draw=ImageDraw.Draw(canvas)
    draw.text((15,12),'Sentinel - deeper team colors / charcoal black',font=title,fill='white')
    for j,label in enumerate(TEAMS):
        src=Image.open(OUT/f'{number}_{view}_{j+1}.png').convert('RGBA')
        src=src.crop(src.getbbox())
        factor=min((cw-16)/src.width,(ch-46)/src.height)
        src=src.resize((round(src.width*factor),round(src.height*factor)),Image.Resampling.LANCZOS)
        x=(j%4)*cw+(cw-src.width)//2;y=82+(j//4)*ch
        canvas.paste(src,(x,y),src)
        draw.text(((j%4)*cw+12,52+(j//4)*ch),label,font=font,fill='white')
    canvas.save(DEST/filename)
figure_sheet('front',1,'sentinel_eight_teams_front.jpg')
figure_sheet('rear',2,'sentinel_eight_teams_back.jpg')

for first,filename in [(1,'shields_teams_red_blue_orange_yellow.jpg'),(5,'shields_teams_purple_black_cyan_green.jpg')]:
    cw,ch=210,280
    canvas=Image.new('RGB',(7*cw,4*ch+48),(37,40,46));draw=ImageDraw.Draw(canvas)
    draw.text((12,10),'Sentinel shields - deeper fields / native game palette',font=title,fill='white')
    for row,index in enumerate(range(first,first+4)):
        for col,name in enumerate(LABELS):
            src=Image.open(OUT/f'{col+1}_close_{index}.png').convert('RGBA');src.thumbnail((204,204),Image.Resampling.LANCZOS)
            x=col*cw+3;y=103+row*ch
            canvas.paste(src,(x,y),src)
    for row,index in enumerate(range(first,first+4)):
        draw.text((10,48+row*ch),TEAMS[index-1],font=title,fill='white')
        for col,name in enumerate(LABELS):
            label=f'{col+1}. {name}'
            assert draw.textlength(label,font=design_font)<=cw-16
            draw.text((col*cw+8,78+row*ch),label,font=design_font,fill='white')
    canvas.save(DEST/filename)
assert len(checks)==120
report={'palette_source':'../ranger-sprite-prototype/output/team-color-audit/native-palette.json',
        'palette_sha256':sha(palette_source),'palette':palette,
        'shader':'sourceRGB * ((1 - maskR) + maskR * rendererTeamRGB), Gamma encoded PNG bytes',
        'source_hashes':{p.name:sha(p) for p in sorted(RAW.glob('*.png'))},'checks':checks,
        'media':{p.name:sha(p) for p in sorted(DEST.glob('*.jpg'))},
        'coverage':'All seven shield patterns in eight player-team palette entries; current relaxed idle, front/rear and close views. CPU emulation of inspected native palette/shader, source albedo deepened, no live game test or export/install. Owner-to-color remapping remains the game setting.'}
(HERE/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
(HERE/'native_palette.json').write_text(json.dumps(palette,indent=2)+'\n')
