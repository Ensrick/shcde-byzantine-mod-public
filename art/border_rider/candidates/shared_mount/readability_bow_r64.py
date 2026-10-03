"""Actual GAME_PPM side/quarter equipment samples after the full review."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_flex_r64 as edit
base=edit.base;OUT=edit.OUT

def main():
    source=OUT/'review_receipt.json';receipt=json.loads(source.read_text())
    assert all(base.sha(Path(p))==h for p,h in receipt['source_hashes'].items())
    s=edit.setup();rows=json.loads((edit.c.OUT/'fit_probe.json').read_text())
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R64_native_side')
    images={};checks=[]
    for i in (15,17,20):
        f,r=edit.apply(s,i,rows);checks.append(r)
        for name,az in [('native_side',-90),('native_quarter',-45)]:
            a=math.radians(az);d=Vector((math.sin(a)*math.cos(math.pi/6),math.cos(a)*math.cos(math.pi/6),-math.sin(math.pi/6)))
            base.hc.gk.aim_camera(cam,Vector((0,-.1,1.5)),d,256/base.hc.GAME_PPM)
            path=OUT/'_frames'/name/f'{i+1:02d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,path,(256,256));images[str(path.relative_to(OUT))]=base.sha(path)
        print('## R64 native side/quarter',i+1,flush=True)
    (OUT/'readability_receipt.json').write_text(json.dumps(dict(source_review_sha256=base.sha(source),script_sha256=base.sha(Path(__file__)),
        px_per_m=base.hc.GAME_PPM,frames=images,checks=checks,installed=False),indent=2))
if __name__=='__main__':main()
