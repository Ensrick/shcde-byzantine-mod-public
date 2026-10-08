import bpy, hashlib, importlib.util, json, math, struct, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r2'
r=json.loads((OUT/'manifest.json').read_text());candidate=OUT/r['candidate'];END=r['frames'][1];SAMPLES=2*(END-25)+1
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(candidate)==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height']
turn.rotation_euler.z=0
if True:
    spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
    comp.setup_camera(320,6);sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.use_persistent_data=True
    comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
    dependencies=[Path(comp.__file__),Path(comp.rs.__file__),ROOT/'art/hoplite/sprites/sprite_config.json',Path(__file__).absolute()]
    before={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dependencies}
    bank={}
    views=[('quarter',2,12,3.5),('side',1,10,3.5),('game',2,30,3.6)]
    if 'proof' in sys.argv:views=[('front',3,10,3.5),('side',1,10,3.5),('quarter',2,12,3.5),('arms_clear',3,10,3.5)]
    if 'final_proof' in sys.argv:views=[('front',3,10,3.5),('arms_clear',3,10,3.5)]
    for name,facing,elev,ortho in views:
        folder=OUT/('proof_final' if 'final_proof' in sys.argv else ('proof_reach' if 'proof' in sys.argv else 'frames'))/name;folder.mkdir(parents=True,exist_ok=True)
        turn.rotation_euler.z=math.radians((3-facing)*45)
        focus=Vector((0,-.04,1.25));angle=math.radians(elev)
        sc.camera.location=focus+Vector((0,-6*math.cos(angle),6*math.sin(angle)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=ortho
        hidden=[]
        if name=='arms_clear':
            for o in sc.objects:
                if not o.hide_render and ('Shield' in o.name or 'cloak |' in o.name):hidden.append(o);o.hide_render=True
        for f in (sorted(set([25,41,57,69,77,85,93,105,125,145])) if 'proof' in sys.argv else range(25,END+1)):
            p=folder/f'{f:03}.png'
            if p.exists():continue
            sc.frame_set(f);bpy.context.view_layer.update();comp.shot(p)
        for o in hidden:o.hide_render=False
        bank[name]={'facing':facing,'elevation_deg':elev,'ortho_scale':ortho,'camera_matrix':[list(x) for x in sc.camera.matrix_world]}
        print('RENDERED',name,flush=True)
    (OUT/('final_proof_cameras.json' if 'final_proof' in sys.argv else ('proof_cameras.json' if 'proof' in sys.argv else 'cameras.json'))).write_text(json.dumps(bank,indent=2))
    assert before=={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dependencies},'Render dependency changed'
    (OUT/('final_proof_render_receipt.json' if 'final_proof' in sys.argv else ('proof_render_receipt.json' if 'proof' in sys.argv else 'render_receipt.json'))).write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'dependencies':before,'native_frame_range':[25,END],'native_fps':30,'rendered_views':list(bank),'source_files_unchanged':True},indent=2))
