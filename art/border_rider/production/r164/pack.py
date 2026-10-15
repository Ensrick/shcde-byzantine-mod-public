"""Pack exact finished pixels with native TSV geometry and complete round trips."""
import argparse,json,hashlib,math
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('block');a=ap.parse_args();src=O/'_work/finished'/a.block;dest=O/'_work/atlas'/a.block
m=json.loads((src/'frames.json').read_bytes());assert m['complete'];assert len({(r['phase_index'],r['horse_facing']) for r in m['frames']})==len(m['frames'])
bank=json.loads((O/'inputs.json').read_bytes());spec=next(x for x in bank['actions'] if x['id']==a.block)
assert {(f['phase_index'],f['horse_facing']) for f in m['frames']}=={(i,f) for i in range(spec['samples']) for f in spec['facings']},'Partial proof cannot be packed as a complete release'
for layer in ('lower','upper'):
    out=dest/layer;out.mkdir(parents=True,exist_ok=True);pages=[[]];x=y=2;rh=0;items=[]
    for r in m['frames']:
        im=r['images'][layer];assert sha(src/im['path'])==im['sha256'] and sha(src/im['mask'])==im['mask_sha256']
        left,top,right,bottom=im['bounds'];w=right-left;h=bottom-top
        if x+w+2>4096:x=2;y+=rh+2;rh=0
        if y+h+2>4096:pages.append([]);x=y=2;rh=0
        item=dict(source=im,box=[left,top,right,bottom],slot=r['phase_index']*8+r['horse_facing'],export_id=r['slot'],page=len(pages)-1,x=x,y=y,w=w,h=h,pivot_x=m['camera']['pivot_px_top_left'][0]-left,pivot_y=bottom-m['camera']['pivot_px_top_left'][1]);items.append(item);pages[-1].append(item);x+=w+2;rh=max(rh,h)
    lines=['slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'];records=[];page_meta=[]
    for pi,page in enumerate(pages):
        height=math.ceil((max(i['y']+i['h'] for i in page)+2)/64)*64;beauty=Image.new('RGBA',(4096,height));mask=Image.new('RGBA',(4096,height))
        for i in page:
            for kind,canvas in [('path',beauty),('mask',mask)]:
                with Image.open(src/i['source'][kind]) as image:canvas.paste(image.crop(i['box']),(i['x'],i['y']))
            r=dict(i,rect_bottom_left=[i['x'],height-i['y']-i['h'],i['w'],i['h']]);records.append(r)
            lines.append('\t'.join(map(str,[i['slot'],0,pi,i['x'],height-i['y']-i['h'],i['w'],i['h'],i['pivot_x']/i['w'],i['pivot_y']/i['h'],64])))
        p=out/f'page{pi}.png';mp=out/f'page{pi}_m.png';beauty.save(p,compress_level=4);mask.save(mp,compress_level=4)
        with Image.open(p) as b,Image.open(mp) as t:
            assert b.getchannel('A').tobytes()==t.getchannel('A').tobytes()
            for i in page:
                box=(i['x'],i['y'],i['x']+i['w'],i['y']+i['h'])
                for kind,saved in [('path',b),('mask',t)]:
                    with Image.open(src/i['source'][kind]) as old:assert saved.crop(box).tobytes()==old.crop(i['box']).tobytes(),(a.block,layer,i['slot'],kind)
        page_meta.append(dict(file=p.name,mask=mp.name,size=[4096,height],sha256=sha(p),mask_sha256=sha(mp)))
    (out/'frames.tsv').write_text('\n'.join(lines)+'\n',encoding='utf8')
    receipt=dict(schema='border_rider_action_atlas/1',action=a.block,layer=layer,pages=page_meta,frames=records,frame_count=len(records),frames_tsv_sha256=sha(out/'frames.tsv'),input_frames_sha256=sha(src/'frames.json'),duration_seconds=m['duration_seconds'],loop=m['loop'],pixels_per_unit=64,installed=False,native_route='Pending: local action slots require private-unit action/timing/relative-aim mapping. Do not register as a carrier-wide replacement.')
    (out/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PACKED',a.block,len(m['frames']),'per layer; every beauty/mask crop round-tripped exactly')
