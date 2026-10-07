"""R116: render a finished cape loop from six angles around the rider (review only).

Open <folder>/_work/segmented/<pre>_loop_fit.blend. Renders every loop sample
from front, front-right, right (weapon side), back, left (shield side) and
front-left at a framing wide enough for the lance, into
<folder>/_work/segmented/views/<view>/NNN.png, and writes <folder>/views_receipt.json.
The scene is not saved or changed. Compose with compose_views_r116.py.
  run_blender.ps1 -Blend <...loop_fit.blend> -Script render_views_r116.py -ScriptArgs <loop_mode>,<folder>
"""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
base=recipe.base
# Viewing directions; the rider faces -Y and his left is +X.
VIEWS={'front':(0,1,-.18),'front_right':(.72,.72,-.18),'right_weapon_side':(1,0,-.18),
       'back':(0,-1,-.18),'left_shield_side':(-1,0,-.18),'front_left':(-.72,.72,-.18)}
TARGET=(0,-.45,1.45);DISTANCE=4.3;SIZE=480

def main():
    mode,folder=sys.argv[sys.argv.index('--')+1:][:2]
    OUT=HERE.parents[1]/'review'/folder;WORK=OUT/'_work/segmented'
    receipt=json.loads((OUT/(mode+'_receipt.json')).read_text())
    assert recipe.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    N=receipt.get('cycle_samples',120);start=receipt['start']
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('BR_R116_Six_Views');frames={}
    for i in range(N):
        bpy.context.scene.frame_set(start+i)
        for view,direction in VIEWS.items():
            path=WORK/'views'/view/f'{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.aim_camera(cam,Vector(TARGET),Vector(direction),DISTANCE)
            base.hc.gk.render_png(cam,path,(SIZE,SIZE));frames[f'{view}/{i+1:03d}.png']=recipe.sha(path)
        if i%15==0:print('## R116 six views rendered',i,'of',N,flush=True)
    (OUT/'views_receipt.json').write_text(json.dumps(dict(source_receipt=mode+'_receipt.json',
        candidate_sha256=receipt['candidate_sha256'],samples=N,views={k:list(v) for k,v in VIEWS.items()},
        target=list(TARGET),distance=DISTANCE,size=SIZE,frames=frames,render_root=str(WORK/'views'),
        review_only=True,installed=False),indent=2),encoding='utf-8')
    print('## R116 six-view frames complete',N,flush=True)

if __name__=='__main__':main()
