"""Correct the descriptive release range from existing grain records; no scene edits."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;p=H/'out/motion_native.json';d=json.loads(p.read_bytes());scene=H/'out/hoplite_tgrip_motion.blend'
assert hashlib.sha256(scene.read_bytes()).hexdigest()==d['sha256']
releases=[g['release_s'] for g in d['dirt']['grains']]
assert all(abs(t*120-round(t*120))<1e-8 for t in releases)
d['dirt']['release_range_s']=[min(releases),max(releases)]
d['dirt']['scope']='Native visible dirt load on correctly oriented cup; authored side-lip impulse plus separating crumb velocities atop measured blade velocity, gravity9.81, conservative floor stop. Releases coincide with native keys. Loop resets dirt near endpoint; not a contact physics or persistent world terrain system.'
p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
print('DESCRIPTIVE_RELEASE_RANGE',d['dirt']['release_range_s'],'scene unchanged')
