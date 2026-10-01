"""R10 loadout cleanup: retire the legacy box case on the left hip."""
import sys,json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import forearms_r9 as r9
r8=r9.r8;r7=r9.r7;r6=r9.r6;base=r9.base
OUT=base.ART/'border_rider'/'review'/'remove_left_case_r10'

def retire_case(stage):
    """Exclude only the legacy bow case, retaining its bookkeeping reference."""
    case=stage.kit['case'];quiver=stage.kit['quiver']
    assert case is not quiver and case.type=='MESH'
    visibility={o.name:o.hide_render for o in bpy.data.objects}
    objects=list(stage.kit['objects'])
    case.hide_render=True
    stage.kit['objects']=[o for o in objects if o is not case]
    assert not quiver.hide_render
    for o in bpy.data.objects:
        if o is not case:assert o.hide_render==visibility[o.name],o.name
    assert stage.kit['objects']==[o for o in objects if o is not case]
    return {'removed_object':case.name,'removed_vertices':len(case.data.vertices),
            'retained_quiver':quiver.name,'render_hidden':case.hide_render,
            'excluded_from_kit_objects':case not in stage.kit['objects']}

def frame(stage,f):
    p6,_=r6.move_arm(stage,f['pose']);f6={**f,'pose':p6}
    p7,_=r7.correct(stage,p6);f7=r7.equipped_frame(stage,f6,p7)
    p8,_=r8.correct(p7)
    return r7.equipped_frame(stage,f7,p8)

def apply(stage,f):
    r6.apply(stage,f)
    return retire_case(stage)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((r9.OUT/'loop_manifest.json').read_text())['source_sha256']
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r6.prepare();r6.padded_materials();r9.thickening(stage)
    materials={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    first=frame(stage,frames[0]);r6.apply(stage,first)
    case=stage.kit['case'];co,tr=base.hc.ac.world_mesh(case)
    assert co[:,0].mean()>0,'Expected the legacy case on actor-left (+X)'
    bounds={'minimum':list(co.min(axis=0)),'maximum':list(co.max(axis=0))}
    retirement=retire_case(stage)
    # Reuse the existing 32 phases only to ensure ordinary pose application does
    # not resurrect the retired item. Geometry/contacts are unchanged from R9.
    for f in frames:
        apply(stage,frame(stage,f))
    base.rs.setup_render(base.CFG,24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('RemoveLeftCaseR10_Review')
    apply(stage,first)
    views={'front':(0,1,-.18),'left':(-1,0,-.15),'front_left':(-1,1,-.2),'back_left':(-1,-1,-.18)}
    for view,d in views.items():
        base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(d),1.32)
        base.hc.gk.render_png(cam,OUT/f'after_{view}.png',(640,640))
        print('## R10 rendered',view,flush=True)
    base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
    base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'manifest.json').write_text(json.dumps({'change':'Retire legacy left-hip box bow case only',
        'retirement':retirement,'original_case_world_bounds_m':bounds,
        'visibility_check_phases':len(frames),'material_signatures':materials,'source_sha256':frozen,
        'coverage':'Case absent from render and kit export list across 32 original idle phases; other object visibility and material graphs preserved. No new collision tests: no pose/geometry changes relative to R9.',
        'author_review':'pending','installed':False},indent=2))
    print('## R10 retired',retirement,flush=True)

if __name__=='__main__':main()
