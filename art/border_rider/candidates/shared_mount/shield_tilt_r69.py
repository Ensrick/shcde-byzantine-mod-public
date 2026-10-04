"""Rigid shield fitting on unchanged R68 shooting poses; no arm/finger edits."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_directions_r68 as source
c=source.c;base=source.base;OUT=HERE.parents[1]/'review/shield_tilt_r69'
DEGREES=12.

def apply(s,f,degrees):
    # Derive from the unmodified measured forearm mount on every frame;
    # do not feed the display fitting into R63's arm-roll solver.
    mount=Matrix.Rotation(math.radians(degrees),4,'Y')@s['mount']
    root=s['shield'];root.matrix_basis=s['stage'].sc.rig.matrix_world@f['pose'].m['lowerarm_l']@mount
    bpy.context.view_layer.update()
    normal=(f['pose'].m['lowerarm_l']@mount).to_3x3().col[2].normalized()
    original=(f['pose'].m['lowerarm_l']@s['mount']).to_3x3().col[2].normalized()
    return dict(tilt_degrees=degrees,painted_face_normal=list(normal),original_face_normal=list(original),face_up_change=normal.z-original.z,
                contacts=c.old.contacts(s),mount=list(map(list,mount)))

def main():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_probe').mkdir(exist_ok=True)
    s=source.source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R69_Shield_Tilt_Probe')
    base.hc.gk.aim_camera(cam,Vector((0,-.40,1.90)),Vector((-1,1,-.18)),1.65)
    f,_=source.source.apply(s,19,rows);f,_=source.apply(s,f,0)
    result=[]
    for deg in (0,12,-12):
        r=apply(s,f,deg);path=OUT/'_probe'/f'tilt_{deg:+d}.png'
        base.hc.gk.render_png(cam,path,(640,640));r['image']=str(path.relative_to(OUT));result.append(r)
        print('## R69 tilt',deg,'up change',r['face_up_change'],'contacts',r['contacts'],flush=True)
    (OUT/'probe.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
