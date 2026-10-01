"""Shorter thigh-aligned quiver only; textured R3 rider and motion preserved."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import quiver_fit_r5 as fit
base,maps=fit.base,fit.maps
OUT=base.ART/'border_rider'/'review'/'quiver_r5'

def protected(stage):
    h=hashlib.sha256()
    q=stage.kit['quiver']
    for obj in sorted(bpy.data.objects,key=lambda o:o.name):
        if obj.type!='MESH' or obj==q:continue
        h.update(obj.name.encode())
        for v in obj.data.vertices:h.update(np.array(v.co,dtype=np.float32).tobytes())
        h.update(np.array(obj.matrix_world,dtype=np.float32).tobytes())
        for material in obj.data.materials:
            h.update(material.name.encode() if material else b'none')
    for b in stage.sc.rig.pose.bones:h.update(np.array(b.matrix_basis,dtype=np.float32).tobytes())
    return h.hexdigest()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((HERE/'_work'/'loop_report.json').read_text())['source_sha256']
    frozen.update({str(p.relative_to(base.REPO)):base.sha(p) for p in
                  (Path(__file__),Path(fit.__file__),Path(maps.__file__))})
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,f'Input changed: {rel}'
    base.rr.wear_on_build(shield=True,team=base.cs.RED)
    stage=base.bid.Stage()
    base.warrior.build_parts()
    frames,_=base.bid.idle_props(stage,base.bid.idle_frames(stage))
    audit=maps.apply(base.warrior)
    base.apply(stage,frames[0])
    for o in base.rr._SCENE['shields'].values():o.hide_render=True
    base.rs.setup_render(base.CFG,24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('QuiverR5_Review')
    views={'right':(1,0,-.2),'front_right':(1,1,-.25),'back_right':(1,-1,-.25)}
    def render(prefix):
        for name,d in views.items():
            base.hc.gk.aim_camera(cam,Vector((-.15,-.12,1.55)),Vector(d),1.65)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{name}.png',(640,640))
            print('## quiver review',prefix,name,flush=True)
    render('before')
    q=stage.kit['quiver']
    leather={i for p in q.data.polygons if p.material_index==0 for i in p.vertices}
    arrows={i for p in q.data.polygons if p.material_index!=0 for i in p.vertices}
    assert leather and arrows and not leather.intersection(arrows)
    arrow_before={i:q.data.vertices[i].co.copy() for i in arrows}
    for i in leather:q.data.vertices[i].co.z*=.72
    checks=[]
    for f in frames:
        base.apply(stage,f)
        old_mouth=q.matrix_world.translation.copy()
        keep=protected(stage)
        placement=fit.fit(stage,.20)
        assert protected(stage)==keep,'Quiver fitting changed protected model/pose'
        assert all(q.data.vertices[i].co==co for i,co in arrow_before.items()),'Arrow geometry changed'
        horse=base.bm.tree_of([stage.sc.horse_mesh])
        rider=base.bm.tree_of([base.warrior._STATE['display']])
        # Include the actual visible original hands; mask topology changes mean
        # source vertex indices are not applied to evaluated hand geometry.
        hands=base.bm.tree_of([bpy.data.objects[base.warrior.ARMS]])
        checks.append({'phase':f['p'],**placement,
                       'horse_pairs':base.bm.crossings([q],horse),
                       'rider_pairs':base.bm.crossings([q],rider),
                       'hand_pairs':base.bm.crossings([q],hands)})
    base.apply(stage,frames[0]);fit.fit(stage,.20)
    for o in base.rr._SCENE['shields'].values():o.hide_render=True
    render('after')
    base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((1,1,-.4)),3.9)
    base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,f'Input changed during review: {rel}'
    report={'change':'Leather body shortened from .58m to .4176m; mouth lower beside right thigh; long axis follows hip-to-knee.',
            'offset_from_thigh_frame_m':.20,'mouth_along_thigh_m':.14,
            'arrow_geometry_unchanged':True,'protected_geometry_material_assignments_pose_unchanged':True,
            'source_sha256':frozen,'textures':audit,'checks':checks,
            'coverage':'32 sampled idle phases for quiver against horse, outfit and actual visible hands; 3 matched still views.',
            'limitations':['Triangle crossings are not continuous collision proof.',
                           'Retrieval/shooting and moving gait not yet reviewed.',
                           'Existing belt suspension has no separate strap mesh; support fitting remains pending.'],
            'author_review':'pending','installed':False}
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    print('## max crossings', {k:max(r[k] for r in checks) for k in ('horse_pairs','rider_pairs','hand_pairs')},flush=True)

if __name__=='__main__':main()
