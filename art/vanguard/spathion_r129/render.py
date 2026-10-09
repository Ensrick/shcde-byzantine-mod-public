"""Current sword/javelin rests with Icon Bearer R3 geometry and steel fittings, no game export."""
import bpy,sys,json,hashlib,argparse
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--sources',type=Path,default=H/'sources.json')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
O=Path(args.out);O.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import adapter,gear_kit as gk,render_sprites as rs,common as checks,importlib.util
sp=importlib.util.spec_from_file_location('shield_r127',H.parent/'appearance_r127/adapter.py');paint=importlib.util.module_from_spec(sp);sp.loader.exec_module(paint)
rows=json.loads((H.parent/'appearance_r127/artwork_manifest.json').read_text());pattern=next(r for r in rows if r['key']=='cross_bs_gold')
sources=json.loads(args.sources.read_text())['groups'];receipts=[]
for kit in ['rest_sword','rest_javelin']:
    source=next(s for s in sources if s['group']==kit);p=Path(source['source']);p=p if p.is_absolute() else R/p;assert checks.sha(p)==source['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    if 'Shared_Humanoid_Height' in bpy.data.objects:bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    bpy.context.view_layer.update()
    meshes={o.name:checks.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
    original_uv={o.name:{u.name:checks.digest([list(d.uv) for d in u.data]) for u in o.data.uv_layers} for o in scene.objects if o.type=='MESH'}
    rigs={o.name:checks.rig_hash(o) for o in scene.objects if o.type=='ARMATURE'}
    mounts={n:[list(r) for r in bpy.data.objects[n].matrix_basis] for n in ['Vanguard_Sword','Vanguard_Belt_Scabbard']}
    paint_change=paint.install(pattern);fit=adapter.fit();paint.set_team(None)
    altered=[n for n,v in meshes.items() if checks.mesh_hash(bpy.data.objects[n])!=v]
    print('CHANGED MESHES',altered,'DECLARED SHIELD UV MESHES',paint_change['shield_meshes'],flush=True)
    assert all(bpy.data.objects[n].data.name in paint_change['shield_meshes'] for n in altered),altered
    assert all(checks.digest([list(d.uv) for d in bpy.data.objects[n].data.uv_layers[u].data])==v for n,layers in original_uv.items() for u,v in layers.items())
    assert all(checks.rig_hash(bpy.data.objects[n])==v for n,v in rigs.items())
    assert all([list(r) for r in bpy.data.objects[n].matrix_basis]==v for n,v in mounts.items())
    bpy.ops.wm.save_as_mainfile(filepath=str(O/(kit+'_spathion_r129.blend')))
    cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset'])
    scene.render.threads=2;scene.render.use_motion_blur=False;scene.cycles.device='GPU'
    pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
    for d in pref.devices:d.use=d.type=='CUDA'
    assert any(d.use for d in pref.devices)
    bpy.data.objects['Ground'].hide_render=True;paint.set_team((.80,.109,.219))
    cam=gk.ensure_camera('Vanguard_R129_Review');out=O/kit;out.mkdir(exist_ok=True);images=[]
    for name,direction in [('front',(0,1,-.15)),('three_quarter',(.65,1,-.23)),('side',(1,0,-.15)),('back',(0,-1,-.15))]:
        gk.aim_camera(cam,Vector((0,0,1.02)),direction,2.8);f=out/(name+'.png');gk.render_png(cam,f,(720,900));images.append(str(f))
    sword=bpy.data.objects['Vanguard_Sword'];scab=bpy.data.objects['Vanguard_Belt_Scabbard']
    rig=sword.parent;grasp=json.loads((R/'art/shared_humanoid/candidates/grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json').read_text())
    palm=rig.matrix_world@rig.pose.bones[sword.parent_bone].matrix@Vector(grasp['body_sockets']['right_palm_power_grip']['translation_m'])
    for name,target,scale in [('grip',palm,.48),('sheath',scab.matrix_world@Vector((0,0,.22)),.68)]:
        gk.aim_camera(cam,target,(.65,1,-.23),scale);f=out/(name+'.png');gk.render_png(cam,f,(760,800));images.append(str(f))
    assert checks.sha(p)==source['sha256']
    receipts.append(dict(kit=kit,source=source,fit=fit,body_meshes=len(meshes),rigs=len(rigs),body_rig_mounts_preserved=True,images=images,proposed=True))
(O/'receipt.json').write_text(json.dumps(receipts,indent=2)+'\n');print('R129 TWO KIT STATIC REVIEW COMPLETE',flush=True)
