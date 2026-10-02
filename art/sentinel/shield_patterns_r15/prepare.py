"""Adjust only the native diamond count and rhombus diagonal lengths."""
import json,math,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'shield_patterns_r14'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
count=12;radius=.680;radial=.162;tangent=.1035;gold='#e2cf74'
layers=[]
for i in range(count):
    a=math.pi/2+i*math.tau/count;c,s=math.cos(a),math.sin(a)
    layers.append(([((radius+dr)*c-dt*s,(radius+dr)*s+dt*c) for dr,dt in [(radial,0),(0,tangent),(-radial,0),(0,-tangent)]],gold))
(HERE/'artwork').mkdir(exist_ok=True)
image=Image.new('RGBA',(3072,3072));draw=ImageDraw.Draw(image)
for points,fill in layers:draw.polygon([((.5+x/2)*3072,(.5-y/2)*3072) for x,y in points],fill=fill)
image.resize((1024,1024),Image.Resampling.LANCZOS).save(HERE/'artwork/diamond_ring.png')
(HERE/'artwork/diamond_ring.json').write_text(json.dumps(layers,separators=(',',':')))
sources=[OLD/'artwork/diamond_ring.json',OLD/'layout.json',OLD/'diamond_ring/Sentinel_diamond_ring_R14.blend']
result={'source_sha256':{str(p):sha(p) for p in sources},'diamond_ring':{'count':count,'center_radius':radius,'radial_half_length':radial,'tangent_half_width':tangent,'color':gold,'phase_radians':math.pi/2,'per_diamond_area_ratio':radial*tangent/(.180*.115)}}
(HERE/'layout.json').write_text(json.dumps(result,indent=2))
