"""Trace the selected reference into vectors; reuse the exact banner emblem recipe."""
from pathlib import Path
import ast,math,json,hashlib
import numpy as np
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[1];REPO=HOPLITE.parents[1]
SOURCE=HOPLITE/'buckle_metal_candidate/hoplite_buckle_metal.blend'
REF=Path('C:/Users/danjo/Downloads/images4.jpg')
IB=REPO/'art/icon_bearer/ib_common.py'
SVG=REPO/'art/shared_gear/shield_icons/four_discs_cross.svg'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))

def tetragrammatic():
    # Read original JPEG as data without modifying it. Same gold selection used
    # by Icon Bearer R38, with finer one-pixel runs rather than its 2x2 cells,
    # its red disk/background. Left B glyphs face outward exactly as supplied.
    image=Image.open(REF).convert('RGB');assert image.size==(447,447)
    px=np.asarray(image)/255.;mask=(px[:,:,0]>.5)&(px[:,:,1]>.30)&(px[:,:,2]<.30)
    layers=[];scale=.46/244
    for y in range(99,347):
        row=[bool(mask[y,x]) for x in range(99,347)];j=0
        while j<len(row):
            if not row[j]:j+=1;continue
            start=j
            while j<len(row) and row[j] and j-start<8:j+=1
            x=99+start;end=99+j
            points=[((a-223)*scale,(223-b)*scale) for a,b in [(x,y),(end,y),(end,y+1),(x,y+1)]]
            layers.append((points,'#e2b32c'))
    assert len(layers)>300
    return layers

def four_discs():
    # The original Icon Bearer function is isolated by AST so importing its whole
    # Blender module cannot create/alter the other unit. Its source is recorded.
    text=IB.read_text(encoding='utf-8');tree=ast.parse(text)
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_emblem')
    code=ast.get_source_segment(text,node);scope={'math':math};exec(compile(code,str(IB),'exec'),scope)
    cross,discs=scope['_emblem'](.56,.56)
    layers=[([(u-.28,.28-v) for u,v in loop],'#e2b32c') for loop in [cross,*discs]]
    return layers,hashlib.sha256(code.encode('utf-8')).hexdigest()

def export(pattern,layers):
    n=1024;s=4;im=Image.new('RGBA',(n*s,n*s));draw=ImageDraw.Draw(im)
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">',f'<title>Hoplite {pattern}: gold artwork, transparent team field</title>']
    for points,fill in layers:
        uv=[((x+.3075)/1.23*n,(.5-z/1.107)*n) for x,z in points]
        draw.polygon([(x*s,y*s) for x,y in uv],fill=fill)
        coords=' '.join(f'{x:.4f},{y:.4f}' for x,y in uv)
        svg.append(f'<polygon points="{coords}" fill="{fill}"/>')
    svg.append('</svg>');(HERE/f'{pattern}.svg').write_bytes(('\n'.join(svg)+'\n').encode('utf-8'))
    im.resize((n,n),Image.Resampling.LANCZOS).save(HERE/f'{pattern}.png')
    return len(layers)

layers,emblem_hash=four_discs()
counts={'tetragrammatic_cross':export('tetragrammatic_cross',tetragrammatic()),'four_discs_cross':export('four_discs_cross',layers)}
contract={'request':'Author approves flower/crescent and requests images4.jpg tetragrammatic cross plus cross with four disks from Icon Bearer standard.', 'base':str(SOURCE),'base_sha256':sha(SOURCE),'allowed':'Shield paint material slot 0 only; new vector art, shader and local render mask hook.','protected':'All geometry, UVs, rigs/fingers, weights, transforms/mounts, other materials and all animations. Three approved pattern scenes frozen; Icon Bearer sources read-only.','target':{'object':'Byzantine_Left_Forearm_Shield','slot':0,'paint_faces':384,'paint_vertices':432,'uv_layer':'UVMap'},'patterns':list(counts),'references':{'tetragrammatic_cross':{'path':str(REF),'sha256':sha(REF),'usage':'Exact unmodified user JPEG read as vector tracing data. Single-pixel gold rows, max 8-source-pixel runs; color rule based on Icon Bearer R38, finer sampling for curves. Red disk/white background omitted. Original publisher/license not established here.','gold_polygons':counts['tetragrammatic_cross'],'scale_metres_per_source_pixel':.46/244},'four_discs_cross':{'path':str(SVG),'sha256':sha(SVG),'recipe':str(IB),'recipe_sha256':sha(IB),'emblem_function_sha256':emblem_hash,'usage':'Exact existing Icon Bearer _emblem function, isolated by AST; 150-wide cross/420 reach, four 28-gon discs radius105 at +/-245. Uniform scale via .56m virtual banner field; gold shield paint. No Icon Bearer edits.','gold_polygons':counts['four_discs_cross']}},'status':'Two new cross pattern appearances pending review'}
write(HERE/'edit_contract.json',contract)
cfg=json.loads((HOPLITE/'shield_icon_candidate/patterns_round1/sprite_config.candidate.json').read_text(encoding='utf-8'));write(HERE/'sprite_config.candidate.json',cfg)
print('Prepared tetragrammatic and exact banner four-disc vectors:',counts,flush=True)
