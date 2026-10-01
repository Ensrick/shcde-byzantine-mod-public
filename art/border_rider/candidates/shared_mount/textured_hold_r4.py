"""Material-only before/after review of R3, one mounted idle pose."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import review as base
import warrior_textures_r4 as maps
OUT = base.ART / 'border_rider' / 'review' / 'textured_hold_r4'

def fingerprint(stage):
    h = hashlib.sha256()
    for obj in sorted(bpy.data.objects, key=lambda x:x.name):
        if obj.type != 'MESH':
            continue
        h.update(obj.name.encode())
        for v in obj.data.vertices:
            h.update(np.array(v.co,dtype=np.float32).tobytes())
        for uv in obj.data.uv_layers:
            for item in uv.data:
                h.update(np.array(item.uv,dtype=np.float32).tobytes())
        h.update(np.array(obj.matrix_world,dtype=np.float32).tobytes())
    for bone in stage.sc.rig.pose.bones:
        h.update(np.array(bone.matrix_basis,dtype=np.float32).tobytes())
    return h.hexdigest()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen = json.loads((HERE/'_work'/'loop_report.json').read_text())['source_sha256']
    for rel,sha in frozen.items():
        assert base.sha(base.REPO/rel)==sha, f'R1 input changed: {rel}'
    base.rr.wear_on_build(shield=True,team=base.cs.RED)
    stage = base.bid.Stage()
    base.warrior.build_parts()
    frames,_ = base.bid.idle_props(stage,base.bid.idle_frames(stage))
    base.apply(stage,frames[0])
    for obj in base.rr._SCENE['shields'].values():
        obj.hide_render=True
    before = fingerprint(stage)
    base.rs.setup_render(base.CFG,24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('TexturedHoldR4_Camera')
    def render(name,direction,target=(0,0,1.4),ortho=3.9,size=640):
        base.hc.gk.aim_camera(cam,Vector(target),Vector(direction),ortho)
        base.hc.gk.render_png(cam,OUT/f'{name}.png',(size,size))
        print('## texture review',name,flush=True)
    render('before_close',(1,1,-.15),(.03,-.1,1.8),1.3)
    audit=maps.apply(base.warrior)
    assert fingerprint(stage)==before, 'Texture operation changed geometry/UV/pose/attachment'
    for name,d in {'front':(0,1,-.32),'left':(-1,0,-.32),
                  'front_left':(-1,1,-.4),'back':(0,-1,-.32)}.items():
        render(name,d)
    render('after_close',(1,1,-.15),(.03,-.1,1.8),1.3)
    render('back_close',(0,-1,-.15),(0,.1,1.8),1.3)
    base.warrior.tint(base.cs.BLUE)
    render('blue_close',(1,1,-.15),(.03,-.1,1.8),1.3)
    assert fingerprint(stage)==before
    for rel,sha in frozen.items():
        assert base.sha(base.REPO/rel)==sha, f'Input changed during review: {rel}'
    audit.update({'source_sha256':frozen,'geometry_uv_pose_attachment_sha256':before,
                  'protected_fingerprint_unchanged':True,
                  'pose':'R3 existing mounted hold; phase 1 only; shield hidden for diagnostic',
                  'renderer':'Cycles, sprite lighting, original maps, red and blue tint',
                  'author_review':'pending','installed':False})
    (OUT/'manifest.json').write_text(json.dumps(audit,indent=2))

if __name__=='__main__':
    main()
