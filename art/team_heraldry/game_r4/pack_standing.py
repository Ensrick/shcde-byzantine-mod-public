"""Pack bounded idle snapshots with unchanged native finishing/mask semantics.

Original installed atlas bytes are never rewritten. Bindings are pinned to their
frozen PNG hashes and actual frame slots. Paired source RGB is never recolored.
"""
import argparse
import concurrent.futures
import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
base=a.out;src=base/'standing/source';dest=base/'standing/package';dest.mkdir(parents=True,exist_ok=True)
plan=json.loads((base/'plan.json').read_bytes());baseline=base/'baseline'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
gold=list(src.glob('**/gold/**/raw/**/frames.json'))
assert len(gold)==111,('Incomplete gold standing inventory',len(gold))
white=list(src.glob('**/white/**/raw/**/frames.json'))
assert len(white)==65,('Incomplete white standing inventory',len(white))
def page_id(man):
    rel=man.parent.relative_to(src);parts=list(rel.parts);parts.remove('gold') if 'gold' in parts else parts.remove('white');parts.remove('raw')
    if 'render' in parts:parts.remove('render')
    return '__'.join(parts)
def finish(man):
    doc=json.loads(man.read_bytes());assert len(doc['frames'])==8 and sorted(f['facing'] for f in doc['frames'])==list(range(8))
    page=page_id(man);bank='gold' if 'gold' in man.parts else 'white';folder=base/'standing/finished'/bank/page;group=man.parent.name
    target=folder/group/'frames.json'
    if not target.exists():
        log=base/'standing/finished'/(bank+'_'+page+'.log');log.parent.mkdir(exist_ok=True)
        command=[sys.executable,str(HERE/'finish_group.py'),'--raw',str(man.parent.parent),'--out',str(folder),'--group',group,'--cache-root',str(base/'standing/shadow_cache')]
        if man.relative_to(src).parts[0]=='Hoplite':command+=['--hoplite']
        with log.open('wb') as f:r=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
        assert r.returncode==0,(log,r.returncode)
    return man,folder/group
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    finished=dict(pool.map(finish,gold+white))
sp=importlib.util.spec_from_file_location('pair',ROOT/'runtime/team-heraldry/pair_white_atlas.py');pair=importlib.util.module_from_spec(sp);sp.loader.exec_module(pair)
pages=[];frame_rows=[];pair_rows=[];checks=[];assets={}
for man in sorted(gold):
    identifier=page_id(man);folder=finished[man];doc=json.loads((folder/'frames.json').read_bytes());unit=man.relative_to(src).parts[0];records=sorted(doc['frames'],key=lambda f:f['facing'])
    white_man=Path(str(man).replace('/gold/','/white/').replace('\\gold\\','\\white\\'))
    white_folder=finished.get(white_man)
    crops=[];x=2;h=0;cam=doc['camera'];H=cam['canvas'][1];px,py=cam['pivot_px_bottom_left']
    for rec in records:
        c=np.array(Image.open(folder/rec['image']).convert('RGBA'));m=np.array(Image.open(folder/rec['mask']).convert('RGBA'));w=c.copy();proof={'raw_alpha_exact':True}
        if white_folder:
            w=np.array(Image.open(white_folder/rec['image']).convert('RGBA'))
            wm=np.array(Image.open(white_folder/rec['mask']).convert('RGBA'))
            assert np.array_equal(m,wm),('White native mask differs',identifier,rec['key'])
            w,proof=pair.freeze_matte(c,w)
        # Icon's current main/native pack uses .94; Vanguard's material adapter
        # already encodes .94 body and 1.0 shield. Sentinel/Hoplite use source R.
        if unit=='IconBearer':m[:,:,0]=np.rint(m[:,:,0].astype(float)*.94).astype(np.uint8)
        box=Image.fromarray(c).getchannel('A').getbbox();left,top,right,bottom=box;cw=right-left;ch=bottom-top
        assert x+cw+2<=2048 and ch>0
        crops.append((rec['facing'],x,c[top:bottom,left:right],w[top:bottom,left:right],m[top:bottom,left:right],(px-left)/cw,(py-(H-bottom))/ch))
        checks.append({'page':identifier,'facing':rec['facing'],**proof});x+=cw+2;h=max(h,ch)
    W=(x+3)//4*4;HH=(h+7)//4*4;ca=np.zeros((HH,W,4),np.uint8);wa=ca.copy();ma=ca.copy()
    for facing,x,c,w,m,pivx,pivy in crops:
        hh,ww=c.shape[:2];ca[2:2+hh,x:x+ww]=c;wa[2:2+hh,x:x+ww]=w;ma[2:2+hh,x:x+ww]=m
        frame_rows.append(f'{identifier}\t{facing}\t{x}\t{HH-2-hh}\t{ww}\t{hh}\t{pivx:.9g}\t{pivy:.9g}')
        assert np.array_equal(ca[2:2+hh,x:x+ww],c) and np.array_equal(ma[2:2+hh,x:x+ww],m)
    assert np.array_equal(ca[:,:,3],wa[:,:,3]) and np.array_equal(ca[:,:,3],ma[:,:,3]) and not ma[:,:,2].any()
    paths={k:dest/(identifier+suffix) for k,suffix in [('gold','.png'),('white','_white.png'),('mask','_m.png')]}
    for k,array in [('gold',ca),('white',wa),('mask',ma)]:Image.fromarray(array).save(paths[k]);assert np.array_equal(np.array(Image.open(paths[k])),array)
    pages.append(f'{identifier}\t{paths["gold"].name}\t{sha(paths["gold"])}\t{paths["mask"].name}\t{sha(paths["mask"])}')
    pair_rows.append(f'{sha(paths["gold"])}\t{paths["white"].name}\t{sha(paths["white"])}\t{W}\t{HH}')
    assets[identifier]=paths
rules=set();bound=[]
def bind(track,prefix,first,last,page):
    folder=baseline/track;rows=list(csv.DictReader((folder/'frames.tsv').open(),delimiter='\t'));meta=json.loads((folder/'manifest.json').read_bytes())
    selected=[r for r in rows if first<=int(r['slot'])<=last]
    assert selected,('Idle route absent from pinned installed bank',track,first,last)
    for number in sorted(set(int(r['page']) for r in selected)):
        filename=meta['pages'][number]['name'];path=track+'/'+filename;hash=plan['installed_assets'][path]['sha256']
        context='units/'+track.split('/units/',1)[1]
        rules.add(f'{hash}\t{prefix}\t{first}\t{last}\t{page}\t{context}')
    bound.append({'track':track,'first':first,'last':last,'page':page,'rows':len(selected)})
for t in plan['tracks']:
    track=t['directory'];parts=track.split('/');file=parts[-1]
    if '/Hoplite/' in track and file in ('body_pikeman_alert','body_pikeman_rest'):
        appearance=parts[-2] if '/variants/' in track else 'chi_rho_clean';pat,beard=appearance.rsplit('_',1)
        if pat=='plain':pat='chi_rho'
        group='alert_private' if file.endswith('_alert') else 'rest_private';last=239 if group=='alert_private' else 255
        bind(track,'ByzantinePreview_'+file+'-',0,last,f'Hoplite__{pat}__{beard}__{group}')
    elif '/Sentinel/' in track and file=='body_archer':
        for bank in range(7):
            for group,start in [('alert',49152),('relaxed',49664)]:bind(track,'ByzantineUnits_body_archer-',start+bank*8192,start+bank*8192+511,f'Sentinel__pattern_{bank+1}__{group}')
    elif '/Vanguard/' in track and file=='body_skirmisher':
        shape='triangular' if '/triangular/' in track else 'kite';pattern=parts[-2] if '/shields/' in track else 'chi_rho_gold'
        for group,start in [('alert_javelin',3552),('rest_javelin',3808),('alert_sword',4064),('rest_sword',4320)]:bind(track,'ByzantineUnits_body_skirmisher-',start,start+255,f'Vanguard__{shape}__{pattern}__{group}')
        for group,start in [('alert_javelin',984),('alert_sword',1240)]:bind(track,'ByzantineUnits_body_skirmisher-',start,start+255,f'Vanguard__{shape}__{pattern}__{group}')
    elif '/IconBearer/' in track and file=='body_bedouin_healer':bind(track,'ByzantineUnits_body_bedouin_healer-',640,895,'IconBearer__idle')
declared={line.split('\t')[0] for line in pages};assert all(line.split('\t')[4] in declared for line in rules)
decoded=[line.split('\t') for line in rules]
for i,left in enumerate(decoded):
    for right in decoded[:i]:
        assert not(left[0]==right[0] and left[1]==right[1] and left[5]==right[5] and int(left[2])<=int(right[3]) and int(right[2])<=int(left[3]) and left[4]!=right[4]),('Ambiguous exact appearance route',left,right)
seen={}
for row in pair_rows:
    f=row.split('\t');value=(f[2],f[3],f[4]);assert f[0] not in seen or seen[f[0]]==value,('Ambiguous paired page',f);seen[f[0]]=value
for name,lines in [('standing-pages.tsv',pages),('standing-frames.tsv',frame_rows),('pairs.tsv',pair_rows),('standing-rules.tsv',sorted(rules))]:
    (dest/name).write_text('\n'.join(lines)+'\n')
receipt={'scope':'Temporary standing/idle color test; original action atlases unchanged','pages':len(pages),'sourceFrames':len(gold+white)*8,'facings':8,'bindings':bound,'rules':len(rules),'pair_checks':checks,'assets':{p.name:sha(p) for p in dest.iterdir() if p.is_file() and p.name!='asset_receipt.json'},'approved':False,'installed':False,'motion_changed':False,'idle_playback':'Held at first approved source pose for this bounded author test'}
(dest/'asset_receipt.json').write_text(json.dumps(receipt,indent=1)+'\n')
print('PACK PASS',len(pages),'normal/white idle pages;',len(rules),'pinned route rules;',len(gold+white)*8,'source frames',flush=True)
# A native-mask reference sheet for self-inspection, same display palette as game.
colors=[(.8,.109,.219),(.058,.572,.831),(.945,.478,.121),(1,.823,.137),(.654,.156,.764),(.435,)*3,(.274,.992,.984),(.301,.831,.129)]
chosen=['Hoplite__chi_rho__clean__alert_private','Sentinel__pattern_1__alert','Vanguard__kite__chi_rho_gold__alert_javelin','Vanguard__triangular__chi_rho_gold__alert_javelin','IconBearer__idle']
sheet=Image.new('RGB',(8*310,5*390),(42,42,42));draw=ImageDraw.Draw(sheet)
for row,key in enumerate(chosen):
    values=next(x.split('\t') for x in frame_rows if x.startswith(key+'\t3\t'));_,_,sx,sy,ww,hh,*_=values;sx,sy,ww,hh=map(int,(sx,sy,ww,hh));ps=assets[key]
    for col,color in enumerate(colors):
        c=np.array(Image.open(ps['white' if col==3 else 'gold']).convert('RGBA'));m=np.array(Image.open(ps['mask']).convert('RGBA'));t=m[:,:,0:1]/255.;c[:,:,:3]=np.rint(c[:,:,:3]*(1-t+t*np.array(color))).clip(0,255).astype(np.uint8)
        top=c.shape[0]-sy-hh;im=Image.fromarray(c[top:top+hh,sx:sx+ww]).resize((ww*2,hh*2),Image.Resampling.NEAREST)
        assert im.width<=300 and im.height<=355
        sheet.paste(im,(col*310+(310-im.width)//2,row*390+25),im)
    draw.text((3,row*390+3),key,fill=(245,245,245))
sheet.save(base/'standing/native_color_test.png')
