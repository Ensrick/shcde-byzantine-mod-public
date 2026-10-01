"""Render the full-idle-checked R16 orientation, plus calibrated overlay points."""
import sys,json,shutil
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_palm_r16 as r16
r14=r16.r14;base=r16.base;r12=r16.r12;OUT=r16.OUT

def main():
    motion=json.loads((OUT/'motion_fit.json').read_text())
    for rel,sha in motion['source_sha256'].items():assert base.sha(base.REPO/rel)==sha,rel
    selected=motion['chosen'];assert selected['max_non_grip_pairs']==0
    stage,frames,frozen=r14.prepare()
    frozen.update(motion['source_sha256'])
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]}
    materials={m.name:r14.r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    r14.apply(stage,frames[0]);a=r16.anatomy(stage,frames[0])
    f=r16.tilt(stage,frames[0],selected['roll_deg'],selected['tilt_x_deg'],selected['tilt_y_deg'])
    r14.apply(stage,f)
    # Explicit semantic anchors in the transient scene only. Original production
    # object names, bone channels, meshes and source scenes are untouched.
    landmarks={**{key:Vector(a[key]) for key in ('wrist','elbow','grip','volar_sleeve_surface')},
               'palm_normal_end':Vector(a['wrist'])+Vector(a['palm_normal'])*.10}
    stringtree=base.bm.tree_of([stage.kit['bow_string']]);world=stage.sc.rig.matrix_world
    nearest=stringtree.find_nearest(world@landmarks['volar_sleeve_surface'])
    landmarks['string_nearest']=world.inverted()@nearest[0]
    for key,pos in landmarks.items():
        obj=bpy.data.objects.new('Diagnostic.BorderRider.Left.'+key,None)
        bpy.context.scene.collection.objects.link(obj);obj.location=world@pos
        obj.empty_display_type='SPHERE';obj.empty_display_size=.01;obj.hide_render=True
        obj['role']='Complaint-specific calibrated landmark, not a generic anatomy guarantee'
    base.rs.setup_render(base.CFG,24);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R16_Checked_Bow_Review')
    target=(Vector(a['wrist'])+Vector(a['elbow'])+Vector(a['grip']))/3
    views={'top':(0,.12,-1),'left':(-1,0,-.25),'front_left':(-1,1,-.45)}
    projected={}
    archive=OUT/'static_trial';archive.mkdir(exist_ok=True)
    for old in [OUT/'proof.json',*(OUT/f'after_{v}.png' for v in (*views,'whole'))]:
        if old.exists():shutil.copy2(old,archive/old.name)
    for view,d in views.items():
        base.hc.gk.aim_camera(cam,world@target,Vector(d),.86)
        base.hc.gk.render_png(cam,OUT/f'after_{view}.png',(800,800))
        projected[view]={}
        for key,pos in landmarks.items():
            uv=world_to_camera_view(bpy.context.scene,cam,world@pos)
            projected[view][key]=[uv.x*800,(1-uv.y)*800]
        print('## R16 checked proof',view,flush=True)
    base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
    base.hc.gk.render_png(cam,OUT/'after_whole.png',(640,640))
    for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]:assert r12.fingerprint(o.data)==protected[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r14.r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'proof.json').write_text(json.dumps({'candidate':{k:v for k,v in selected.items() if k!='checks'},'anatomy':a,'semantic_landmarks_actor_m':{k:list(v) for k,v in landmarks.items()},'screen_landmarks_px':projected,'checks':selected['checks'],'source_sha256':frozen,'protected_meshes':protected,'materials':materials,'arm_fingers_pose_objects_unchanged':True,'grip_center_unchanged':True,'scope':'Bow-only roll and bounded rigid tilt about unchanged grip; no arm edits.','author_review':'pending','installed':False},indent=2))

if __name__=='__main__':main()
