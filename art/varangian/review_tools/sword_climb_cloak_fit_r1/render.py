import bpy, hashlib, importlib.util, json, math, struct, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import sys
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT,OUT,ACTION,review_device
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));candidate=OUT/r['candidate'];END=r['frames'][1];SAMPLES=2*END+1
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(candidate)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.rotation_euler.z=0
if True:
    spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
    comp.setup_camera(400,6);
    if ACTION=='climb':
        bpy.data.objects['Ground'].hide_render=True
    device=review_device(sc);sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
    comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
    dependencies=[Path(comp.__file__),Path(comp.rs.__file__),ROOT/'art/hoplite/sprites/sprite_config.json',Path(__file__).absolute(),Path(__file__).absolute().parent/'common.py']
    before={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dependencies}
    bank={}
    fit=json.loads((OUT/'camera_fit.json').read_text(encoding='utf-8')) if (OUT/'camera_fit.json').exists() else None
    views=[('game',2,30,3.8),('quarter',2,15,3.2),('side',1,15,3.6)]
    if fit and not any(x in sys.argv for x in ('diagnose','proof','final_proof')):
        assert fit['candidate_sha256']==r['candidate_sha256']
        views=[(n,fit['views'][n]['facing'],fit['views'][n]['elevation_deg'],fit['views'][n]['ortho_scale']) for n in ('game','quarter','side')]
    if 'diagnose' in sys.argv:
        views=[('front',3,15,4.8),('side',1,15,4.8)]
        for o in sc.objects:
            if o.type=='MESH' and 'cloak |' in o.name:o.hide_render=True
        if 'body_only' in sys.argv:
            sc.render.resolution_x=sc.render.resolution_y=300;sc.cycles.samples=3
            views=[('quarter',2,15,3.2),('side',1,15,3.2)]
            for o in sc.objects:
                if 'Shield' in o.name or o.name.endswith('Weapon'):o.hide_render=True
    if 'proof' in sys.argv:views=[('front',3,10,4.8),('side',1,10,4.8),('quarter',2,12,4.8),('arms_clear',3,10,4.8)]
    if 'final_proof' in sys.argv:views=[('front',3,10,4.8),('arms_clear',3,10,4.8)]
    for name,facing,elev,ortho in views:
        folder=OUT/('diagnose_g' if 'diagnose' in sys.argv else ('proof_final' if 'final_proof' in sys.argv else ('proof_reach' if 'proof' in sys.argv else 'frames')))/name;folder.mkdir(parents=True,exist_ok=True)
        turn.rotation_euler.z=math.radians((3-facing)*45)
        focus=Vector(fit['views'][name]['focus']) if fit and name in fit['views'] and not any(x in sys.argv for x in ('diagnose','proof','final_proof')) else Vector((0,0,.72));angle=math.radians(elev)
        sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=ortho
        hidden=[]
        if name=='arms_clear':
            for o in sc.objects:
                if not o.hide_render and ('Shield' in o.name or 'cloak |' in o.name):hidden.append(o);o.hide_render=True
        for f in (list(range(0,91,4))+[96,110,132,162] if 'body_only' in sys.argv else ([0,6,12,18,24,30,45,60,90,132] if 'diagnose' in sys.argv else (sorted(set([0,12,18,24,36,48,60,78,102,132,162])) if 'proof' in sys.argv else range(0,END+1)))):
            p=folder/f'{f:03}.png'
            if p.exists():continue
            sc.frame_set(f);bpy.context.view_layer.update();comp.shot(p)
        for o in hidden:o.hide_render=False
        bank[name]={'facing':facing,'elevation_deg':elev,'ortho_scale':ortho,'focus':list(focus),'camera_matrix':[list(x) for x in sc.camera.matrix_world]}
        print('RENDERED',name,flush=True)
    (OUT/('final_proof_cameras.json' if 'final_proof' in sys.argv else ('proof_cameras.json' if 'proof' in sys.argv else 'cameras.json'))).write_text(json.dumps(bank,indent=2))
    after={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dependencies}
    assert before==after,'Production renderer dependencies changed during capture'
    (OUT/'render_receipt.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'renderer_dependencies':before,'dependencies_unchanged':True,'views':bank,'frames':[0,END],'native_frame_count_per_complete_view':END+1,'fps':30,'resolution':[sc.render.resolution_x,sc.render.resolution_y],'samples':sc.cycles.samples,'motion_blur':sc.render.use_motion_blur,'device':device,'author_review':'pending'},indent=2))
    print('DEATH_RENDER_READY',flush=True)
