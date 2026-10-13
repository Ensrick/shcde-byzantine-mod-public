"""Private failed-solve visual diagnostic; never a finished action or approval."""
from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
reference=read(W/'head_turn_protected.json')
p=R/reference['source']['scene'];assert sha(p)==reference['source']['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
names=[x['candidate'] for x in read(H.parent/'helmet_steel_r108/scene_receipt.json')['materials']]
approval=read(H.parent/'helmet_steel_r108/author_approval.json')
with bpy.data.libraries.load(str(R/approval['scene']),link=False) as (_,dst):dst.materials=names
for i,m in enumerate(dst.materials):
    assert graph(m)==reference['helmet_graphs'][i]
    slot=bpy.data.objects['R97_Cataphract_Helmet'].material_slots[i];slot.link='OBJECT';slot.material=m
cfg=read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
s.render.threads=2;s.render.use_motion_blur=False;s.render.use_border=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=gk.ensure_camera('R109 Failed-solve diagnostic')
source=bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1']
ob=source.copy();ob.data=source.data.copy();ob.name='R109 Diagnostic Cloth';s.collection.objects.link(ob)
ob.parent=None;ob.animation_data_clear();ob.matrix_world=Matrix.Identity(4)
for m in ob.modifiers:
    if m.type=='CLOTH':m.show_render=m.show_viewport=False
records=[]
for version in ['source','L','M']:
    source.hide_render=version!='source';ob.hide_render=version=='source'
    if version!='source':
        a=np.load(W/f'head_turn_native_cloth_{version}_cycle_10.npz')['last_cycle']
        keys(ob,a,list(range(145)),'Diagnostic ')
        ob.data.vertices.foreach_set('co',a[0].astype(np.float32).ravel());ob.data.update()
    for f in ([0] if version=='source' else [0,72]):
        s.frame_set(f);bpy.context.view_layer.update()
        for name,direction in {'rear':(.65,-1,-.3),'side':(1,0,-.2),'front':(-.65,1,-.3)}.items():
            gk.aim_camera(cam,(0,0,1.6),direction,2.1)
            dest=W/'diagnostics'/f'{version}_{f:03d}_{name}.png';dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists()
            gk.render_png(cam,dest,(640,640));records.append({'path':dest.relative_to(R).as_posix(),'sha256':sha(dest)})
        print('## R109 diagnostic',version,f,flush=True)
(H/'failed_solve_visual_diagnostic.json').write_text(json.dumps({'status':'FAILED-SOLVE DIAGNOSTIC ONLY','images':records},indent=2)+'\n',encoding='utf8')
