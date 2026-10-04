"""Cant the shield's upper rim inward; retain the R69 forearm fitting and poses."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shield_tilt_r69 as prior
source=prior.source;c=prior.c;base=prior.base
OUT=HERE.parents[1]/'review/shield_inward_r70'
PIVOT=Vector((0,-.017,-.007363))

def target_trees(s):
    stage=s['stage']
    objects={'bow':[stage.kit['bow']],'string':[s['string']],
        'arrow':[] if s['arrow'].hide_render else [s['arrow']],
        'torso':[s['parts']['upper']],'horse':[stage.sc.horse_mesh]}
    return {k:base.bm.tree_of(v) if v else None for k,v in objects.items()}

def contacts(s,targets):
    shields=[base.bm.tree_of([o]) for o in s['shieldparts']]
    return {k:sum(len(shield.overlap(tree)) for shield in shields) if tree else 0 for k,tree in targets.items()}

def apply(s,f,degrees,proximal_m=0,targets=None):
    # Shield-local Y is the board's top direction. Negative cant swings the
    # painted face inward across the forearm. A bounded proximal slide moves
    # the attachment along that same forearm, never off the arm's radial mount.
    roll=Matrix.Rotation(math.radians(8),4,'Y')@s['mount']
    roll.translation.y-=proximal_m
    cant=Matrix.Translation(PIVOT)@Matrix.Rotation(math.radians(degrees),4,'Y')@Matrix.Translation(-PIVOT)
    mount=roll@cant
    s['shield'].matrix_basis=s['stage'].sc.rig.matrix_world@f['pose'].m['lowerarm_l']@mount
    bpy.context.view_layer.update()
    normal=(f['pose'].m['lowerarm_l']@mount).to_3x3().col[2].normalized()
    return dict(inward_degrees=degrees,proximal_m=proximal_m,painted_face_normal=list(normal),contacts=contacts(s,targets or target_trees(s)),mount=list(map(list,mount)))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    s=source.source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R70_Shield_Probe')
    report=[]
    for phase in (20,1):
        f,_=source.source.apply(s,phase-1,rows);f,_=source.apply(s,f,0)
        for deg in (0,15,-15):
            r=apply(s,f,deg);r['phase']=phase;report.append(r)
            for view,v in {'front_left':(-1,1,-.18),'rear_left':(-1,-1,-.15)}.items():
                base.hc.gk.aim_camera(cam,Vector((0,-.40,1.90)),Vector(v),1.65)
                path=OUT/'_probe'/f'{phase:02d}_{deg}_{view}.png';path.parent.mkdir(exist_ok=True)
                base.hc.gk.render_png(cam,path,(640,640))
            print('## R70 probe',phase,deg,r['contacts'],flush=True)
    (OUT/'probe.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
