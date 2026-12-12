"""Native-style GUI review: Armorer choice and nine-good Armory inventory."""
from pathlib import Path
import base64,json,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
HERE=Path(__file__).resolve().parent;ART=HERE/'review/gui_r1'
REF=HERE/'_native/gui_reference';OUT=HERE/'_native/gui_r1';OUT.mkdir(parents=True,exist_ok=True)
RECEIPT=HERE/'gui_r1_layout_receipt.json'
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
TITLE=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
COUNT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
SMALL=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
HEADER=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
BG=(43,44,40,255)

def native(key):return Image.open(REF/(key.replace(' ','_')+'.png')).convert('RGBA')
def icon(name,state='normal'):
    return Image.open(ART/f'medium_armor_{state}.png').convert('RGBA') if name=='Medium' else native('UISprites I'+('041' if state=='normal' else '042'))
def small(im,n=50):return im.resize((n,n),Image.Resampling.LANCZOS)
def data(path):return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')

def buttons():
    # Native border only; replace its weapon-bearing center with a clean
    # native parchment sample. Derived native pixels remain git-ignored.
    source=native('UI-Buttons N001');frame=source.copy()
    paper=native('UI-HUD 003').crop((450,100,536,186))
    frame.paste(paper,(14,14))
    for name in ['Medium','Heavy']:
        for selected in [False,True]:
            out=frame.copy();body=icon(name,'hover' if selected else 'normal')
            if selected:
                a=body.getchannel('A').point(lambda v:255 if v>96 else 0)
                edge=ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)),a).filter(ImageFilter.GaussianBlur(.5))
                halo=Image.new('RGBA',(100,100),(255,226,138,0));halo.putalpha(edge);out.alpha_composite(halo,(7,7))
            out.alpha_composite(body,(7,7))
            out.save(OUT/f'{name.lower()}_button_{"selected" if selected else "normal"}.png')

GOODS=[('Bows',27,12),('Spears',31,18),('Maces',35,6),('Crossbows',29,8),('Pikes',33,10),('Swords',37,14),('Leather',39,16),('Medium',None,12),('Heavy',41,9)]
def panel(title):
    out=native('UI-HUD 003').resize((800,170),Image.Resampling.LANCZOS)
    ImageDraw.Draw(out).text((30,24),title,font=TITLE,fill='#231b14');return out
def armorer(selected='Medium',current='Medium'):
    out=panel('Armorer');d=ImageDraw.Draw(out)
    out.alpha_composite(small(native('UISprites I007'),55),(56,71));d.text((70,131),'Iron',font=FONT,fill='#31271c')
    d.text((160,68),'Producing: '+current+' armor',font=FONT,fill='#231b14')
    if selected!=current:d.text((160,90),'Next: '+selected+' armor',font=FONT,fill='#231b14')
    for i,name in enumerate(['Heavy','Medium']):
        button=Image.open(OUT/f'{name.lower()}_button_{"selected" if name==selected else "normal"}.png').convert('RGBA')
        out.alpha_composite(small(button,57),(380+i*57,85));d.text((408+i*57,148),name,font=SMALL,anchor='mm',fill='#231b14')
    return out
def armory():
    out=panel('Armory');d=ImageDraw.Draw(out)
    for i,(name,key,count) in enumerate(GOODS):
        image=icon('Medium') if key is None else native(f'UISprites I{key:03}')
        x=20+i*52;out.alpha_composite(small(image),(x,68));d.text((x+25,139),str(count),font=COUNT,anchor='mm',fill='#231b14')
    out.alpha_composite(small(native('UISprites J008')),(494,29));return out

def main():
    buttons();a=armorer();b=armory();queued=armorer('Heavy','Medium')
    for name,im in [('armorer_panel',a),('armory_panel',b),('armorer_queued_panel',queued)]:im.save(OUT/(name+'.png'))
    sheet=Image.new('RGBA',(900,760),BG);d=ImageDraw.Draw(sheet)
    d.text((40,25),'Medium armor — GUI first look',font=HEADER,fill='#eee5d3')
    d.text((40,62),'Native-size interface preview; sample stock values.',font=SMALL,fill='#c7bcaa')
    d.text((40,110),'Armorer: Heavy / Medium production choice',font=SMALL,fill='#ddd0b8');sheet.alpha_composite(a,(50,140))
    d.text((40,345),'Armory: Medium placed between Leather and Heavy',font=SMALL,fill='#ddd0b8');sheet.alpha_composite(b,(50,375))
    # Use native-size icons again for a compact footer, without rescaling text.
    for i,(name,key,_) in enumerate(GOODS[6:]):
        im=icon('Medium') if key is None else native(f'UISprites I{key:03}')
        sheet.alpha_composite(small(im),(170+i*200,610));d.text((195+i*200,684),name+' armor',font=FONT,anchor='mm',fill='#e6dcc8')
    sheet.convert('RGB').save(OUT/'gui_first_look.png')
    resources={'background':data(REF/'UI-HUD_003.png'),'iron':data(REF/'UISprites_I007.png'),'market':data(REF/'UISprites_J008.png')}
    for name in ['heavy','medium']:
        for state in ['normal','selected']:resources[f'{name}_{state}']=data(OUT/f'{name}_button_{state}.png')
    slots=[]
    for i,(name,key,count) in enumerate(GOODS):
        normal=ART/'medium_armor_normal.png' if key is None else REF/f'UISprites_I{key:03}.png'
        hover=ART/'medium_armor_hover.png' if key is None else REF/f'UISprites_I{key+1:03}.png'
        slots.append({'name':name,'count':count,'normal':data(normal),'hover':data(hover),'x':20+i*52})
    template='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Medium armor — GUI review</title>
<style>*{box-sizing:border-box}body{margin:0;background:#292c28;color:#eee5d3;font:16px Segoe UI,Arial,sans-serif}main{max-width:900px;margin:30px auto;padding:0 30px}h1{font-size:29px;font-weight:600;margin:0 0 8px}h2{font-size:18px;font-weight:500;margin:28px 0 12px}p{color:#c7bcaa;line-height:1.5}button,input{font:inherit}.viewport{overflow-x:auto;border-radius:3px}.panel{position:relative;width:800px;height:170px;background-size:800px 170px;color:#231b14;font:16px Arial,sans-serif}.panel h3{position:absolute;left:30px;top:24px;margin:0;font-size:22px;font-weight:400}.iron{position:absolute;width:55px;height:55px;left:56px;top:71px}.iron-label{position:absolute;left:70px;top:131px}.producing{position:absolute;left:160px;top:68px}.next{position:absolute;left:160px;top:90px}.modes{position:absolute;left:380px;top:85px;display:flex;gap:0}.mode{position:relative;display:block;width:57px;cursor:pointer;text-align:center}.mode input{position:absolute;inset:0;opacity:0;width:57px;height:57px;margin:0;cursor:pointer}.mode img{width:57px;height:57px;display:block}.mode span{display:block;margin-top:3px;font:14px Segoe UI,sans-serif}.mode:has(input:focus-visible){outline:2px solid #452c12;outline-offset:2px}.good{position:absolute;top:68px;width:50px;height:50px;border:0;background:none;padding:0;cursor:pointer}.good img{position:absolute;inset:0;width:50px;height:50px}.good .hover{opacity:0}.good:hover .hover,.good:focus-visible .hover{opacity:1}.good:focus-visible{outline:1px solid #694b25}.count{position:absolute;top:126px;width:50px;text-align:center;font-size:22px}.market{position:absolute;width:50px;height:50px;left:494px;top:29px}.controls{display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin:12px 0 0;font-size:14px;color:#c7bcaa}.controls button{color:#eee2ca;background:#41443a;border:1px solid #757865;padding:7px 12px;border-radius:4px;cursor:pointer}.controls input{width:75px;color:#eee2ca;background:#34372f;border:1px solid #757865;border-radius:3px;padding:6px}.readout{min-height:22px;color:#dcc8a8;font-size:14px}.comparison{max-width:100%;height:auto}.note{font-size:13px;border-top:1px solid #494c41;padding-top:16px;margin-top:26px}a{color:#d9bb7e}</style>
<main><h1>Medium armor — GUI review</h1><p>The approved lamellar, rendered for the game’s interface. These panels use native GUI artwork and illustrative stock values.</p>
<h2>Armorer · choose Heavy or Medium</h2><div class="viewport"><section class="panel" id="armorer" aria-label="Armorer preview"><h3>Armorer</h3><img class="iron" alt="Iron input"><span class="iron-label">Iron</span><span class="producing" id="producing">Producing: Medium armor</span><span class="next" id="next"></span><div class="modes" role="radiogroup" aria-label="Armor to produce next"><label class="mode"><input type="radio" name="armor" value="Heavy" aria-label="Heavy armor"><img id="heavy-button" alt=""><span>Heavy</span></label><label class="mode"><input type="radio" name="armor" value="Medium" checked aria-label="Medium armor"><img id="medium-button" alt=""><span>Medium</span></label></div></section></div>
<div class="controls"><button id="finish-batch">Complete sample batch</button><span>A new choice takes effect after the current batch.</span></div>
<h2>Armory · weapon and armor stock</h2><div class="viewport"><section class="panel" id="armory" aria-label="Armory preview"><h3>Armory</h3><img class="market" alt="Market shortcut"></section></div><div class="controls"><label>Sample Medium stock <input id="sample-count" type="number" min="0" max="9999" value="12"></label></div><p class="readout" id="selection" aria-live="polite">Hover or focus an icon to inspect its name and highlight.</p>
<h2>Icon beside the existing armor types</h2><img class="comparison" src="native_armor_comparison.png" alt="Leather, Medium and Heavy armor icons at source and display sizes"><p class="note">GUI candidate for review. It is not installed or connected to game stock. Native game artwork is used only in this local preview. Armor: Viking lamellar armor by nordwar, CC BY 4.0.</p></main>
<script>const assets=ASSET_DATA;const goods=GOODS_DATA;let selected='Medium',current='Medium';document.querySelectorAll('.panel').forEach(p=>p.style.backgroundImage=`url("${assets.background}")`);document.querySelector('.iron').src=assets.iron;document.querySelector('.market').src=assets.market;
function sync(){document.querySelector('#producing').textContent='Producing: '+current+' armor';document.querySelector('#next').textContent=selected===current?'':'Next: '+selected+' armor';for(const name of ['heavy','medium'])document.querySelector('#'+name+'-button').src=assets[name+'_'+(selected.toLowerCase()===name?'selected':'normal')];}
document.querySelectorAll('input[name=armor]').forEach(r=>r.addEventListener('change',()=>{selected=r.value;sync()}));document.querySelector('#finish-batch').addEventListener('click',()=>{current=selected;sync()});
for(const good of goods){const b=document.createElement('button');b.className='good';b.style.left=good.x+'px';b.title=good.name+(good.name==='Medium'||good.name==='Heavy'?' armor':'');b.setAttribute('aria-label',b.title);for(const [state,src] of [['normal',good.normal],['hover',good.hover]]){const img=document.createElement('img');img.src=src;img.alt='';img.className=state;b.append(img)}const show=()=>document.querySelector('#selection').textContent=b.title+' · '+document.querySelector('[data-count="'+good.name+'"]').textContent+' in stock';b.addEventListener('mouseenter',show);b.addEventListener('focus',show);b.addEventListener('click',show);const count=document.createElement('span');count.className='count';count.dataset.count=good.name;count.style.left=good.x+'px';count.textContent=good.count;document.querySelector('#armory').append(b,count)}document.querySelector('#sample-count').addEventListener('input',e=>{let n=Math.max(0,Math.min(9999,Number(e.target.value)||0));document.querySelector('[data-count=Medium]').textContent=n;document.querySelector('#selection').textContent='Medium armor · '+n+' in stock'});sync();</script></html>'''
    template=template.replace('ASSET_DATA',json.dumps(resources)).replace('GOODS_DATA',json.dumps(slots))
    template=template.replace('src="native_armor_comparison.png"','src="'+data(OUT/'native_armor_comparison.png')+'"')
    (OUT/'index.html').write_text(template,encoding='utf-8')
    for r in json.loads((REF/'manifest.json').read_text())['sprites']:
        assert hashlib.sha256((REF/r['file']).read_bytes()).hexdigest()==r['sha256']
    # Nine full-size icons fit the parchment, with the market control separate.
    assert all(slots[i]['x']+50<=slots[i+1]['x'] for i in range(8))
    assert slots[-1]['x']+50<494 and 494+50<556
    RECEIPT.write_text(json.dumps({'status':'GUI preview; not installed',
        'panels':{'native_canvas':[800,170],'inventory_icon':[50,50],'production_button':[57,57]},
        'inventory_left':20,'inventory_step':52,'inventory_slots':[{'name':g['name'],'x':g['x']} for g in slots],
        'medium_after':'Leather','medium_before':'Heavy','market_rect':[494,29,50,50],
        'production_modes':['Heavy','Medium'],'production_preview':'Separate current and next choice; sample completion commits queued choice',
        'counts':'Illustrative only, editable 0..9999 in review controls','native_assets_hashes_verified':True,
        'notes':'Panel layout based on installed XAML. Fonts rendered with Arial/Segoe UI approximation; browser is not the game renderer.'},indent=2))
    print('GUI panels, buttons and interactive review ready:',OUT/'index.html')

if __name__=='__main__':main()
