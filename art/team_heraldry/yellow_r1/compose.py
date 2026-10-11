"""Native encoded-RGB team multiply on matched Cycles beauty/mask images."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
OUT=Path('C:/CodexArtReviews/yellow_team_heraldry_r1')
P=Path('C:/CodexArtReviews/hoplite_shield_gold_r52')
TEAMS={'yellow':np.array((1,.823,.137)),'red':np.array((.8,.109,.219)),'blue':np.array((.058,.572,.831))}
BG=(37,40,46);records={};pairs={}
font=lambda n:ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',n)

def tinted(path,mask,team):
    for p in (path,mask):records[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
    a=np.array(Image.open(path).convert('RGBA'))
    m=np.array(Image.open(mask).convert('RGBA'))[:,:,0:1]/255
    assert a.shape[:2]==m.shape[:2]
    a[:,:,:3]=np.rint(a[:,:,:3]*(1-m+m*TEAMS[team])).astype(np.uint8)
    return Image.fromarray(a)

def images(unit,pattern,view='close',shape=None):
    if unit=='Hoplite':
        white=OUT/f'Hoplite/raw/{pattern}/{view}/p22_f3.png'
        gold=P/f'raw/{pattern}/{view}/p22_f3.png'
        wm=white.with_name('p22_f3_raw_m.png');gm=gold.with_name('p22_f3_raw_m.png')
    else:
        folder=OUT/unit/'raw'
        if shape:folder/=shape
        folder=folder/pattern/view
        gold=folder/'gold.png';white=folder/'white.png';gm=wm=folder/'mask.png'
    ag=np.array(Image.open(gold).convert('RGBA'));aw=np.array(Image.open(white).convert('RGBA'))
    assert ag.shape==aw.shape,(unit,pattern,view)
    alpha_max=int(np.abs(ag[:,:,3].astype(int)-aw[:,:,3].astype(int)).max())
    assert alpha_max==0,(unit,pattern,view,'silhouette changed',alpha_max)
    mg=np.array(Image.open(gm));mw=np.array(Image.open(wm))
    assert np.array_equal(mg,mw),(unit,pattern,'team mask changed')
    valid=(ag[:,:,3]>240)&(mg[:,:,0]<8)
    changed=int(np.sum(valid&(np.max(np.abs(ag[:,:,:3].astype(int)-aw[:,:,:3].astype(int)),axis=2)>5)))
    assert changed>10,(unit,pattern,'no visible artwork change')
    pairs[unit+'/'+str(shape)+'/'+pattern+'/'+view]={'alpha_exact':True,'mask_exact':True,'changed_fixed_pixels_above5':changed}
    result=[]
    for path,mask,team in ((gold,gm,'yellow'),(white,wm,'yellow'),(gold,gm,'red'),(gold,gm,'blue')):
        im=tinted(path,mask,team)
        if unit=='Hoplite' and view=='close':im=im.crop((122,50,520,760))
        result.append(im)
    return result

def sheet(path,title,rows,cell=(270,330)):
    w,h=cell;im=Image.new('RGB',(w*4,h*len(rows)+88),BG);d=ImageDraw.Draw(im)
    d.text((12,8),title,font=font(23),fill='white')
    for i,s in enumerate(('Yellow / normal gold','Yellow / white artwork','Red / gold','Blue / gold')):
        d.text((i*w+10,48),s,font=font(18),fill='white')
    for j,(name,pics) in enumerate(rows):
        y=88+j*h
        for i,pic in enumerate(pics):
            d.text((i*w+10,y+3),name,font=font(17),fill=(227,231,237))
            pic=pic.copy();pic.thumbnail((w-20,h-38),Image.Resampling.LANCZOS)
            im.paste(pic,(i*w+(w-pic.width)//2,y+32),pic)
    im.save(path)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--partial',action='store_true');args=ap.parse_args()
    hop_patterns=['chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star']
    names=['Chi-Rho','Cross + four Bs','Cross + four discs','Compass / star']
    overview=[]
    for unit in ('Hoplite','Sentinel'):
        rows=[(name,images(unit,p)) for p,name in zip(hop_patterns,names)]
        sheet(OUT/f'{unit}_patterns.png',f'{unit} | gold artwork becomes white only on yellow',rows)
        overview.append((unit,images(unit,'four_discs_cross')))
    if not args.partial:
        for shape in ('kite','triangular'):
            patterns=['chi_rho_gold','cross_bs_gold','four_discs_gold','chevrons_gold','diagonal_gold']
            labels=['Chi-Rho','Cross + four Bs','Cross + four discs','Chevrons','Diagonal stripes']
            rows=[(name,images('Vanguard',p,shape=shape)) for p,name in zip(patterns,labels)]
            sheet(OUT/f'Vanguard_{shape}_patterns.png',f'Vanguard {shape} | artwork only; metal bosses keep their color',rows)
            overview.append(('Vanguard / '+shape,images('Vanguard','four_discs_gold',shape=shape)))
        iconrows=[(view,images('IconBearer','eagle',view=view)) for view in ('quarter','rear')]
        sheet(OUT/'IconBearer_standard.png','Icon Bearer | white artwork; armor and standard fittings stay gold',iconrows,(300,490))
        overview.append(('Icon Bearer',images('IconBearer','eagle',view='quarter')))
    sheet(OUT/'all_units_comparison.png','Shared heraldry | matched source renders, not game screenshots',overview,(290,330))
    (OUT/'visual_checks.json').write_text(json.dumps({'status':'source review; not exported or installed',
        'team_method':'Exact native encoded-RGB multiply using source mask red channel',
        'pairs':pairs,'source_images':records,'partial':args.partial},indent=2)+'\n')
    print('COMPOSED',len(pairs),'matched comparisons; silhouettes and masks exact')

if __name__=='__main__':main()
