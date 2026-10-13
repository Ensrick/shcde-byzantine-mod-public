"""R38 read-only matched raw cape probe. No native saves or cloth solving."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
OLD_MEDIA = REPO / 'art/lord/varangian_base/walk_cloak_r37/media_uniform_v1'
OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/probe_media')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
OLD = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/native_samples.npz')
INPUT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1/input.npz')
NEW = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_probe_v1/native/native_samples.npz')
COMPLETE = NEW.parent / 'PROBE_COMPLETE.json'
CAPE = 'Lord_R38_Raw_Probe_Cape'
VIEWS = {'rear': (0, 4, .1), 'right_side': (-4, 0, .1)}
FRAMES = (120, 150, 180, 210)
SIZE = (640, 720)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def require(value, text):
    if not value:
        raise RuntimeError(text)

def write_new(path, record):
    with Path(path).open('x', encoding='utf-8') as file:
        json.dump(record, file, indent=2)
        file.write('\n')

def module(path, name):
    sys.path.insert(0,str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--frames', nargs='+', type=int, choices=FRAMES, default=list(FRAMES))
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    freeze = json.loads((OWN/'FREEZE_V4.json').read_text())
    for relative, digest in freeze['repo_files'].items():
        require(sha(REPO/relative) == digest, 'Frozen recipe/dependency changed: '+relative)
    require(sha(SOURCE) == '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4', 'R34 source changed')
    require(Path(bpy.data.filepath).resolve() == SOURCE.resolve(), 'Wrong immutable actor opened')
    require(sha(OLD) == '941a2ce7ea8dca850310ffb74b31c27b3d4b35c77ea88e38699ed40baae2a2a6', 'R37 raw changed')
    require(sha(INPUT) == 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f', 'Uniform fitted input changed')
    require(COMPLETE.exists(), 'Wait for completed actual native probe')
    complete = json.loads(COMPLETE.read_text())
    require(complete['actual_samples'] == 241 and complete['selected'] == [120,240]
            and complete['bending_damping'] == .02 and complete['source_sha256'] == sha(SOURCE)
            and complete['native_samples_sha256'] == sha(NEW), 'Probe completion authority mismatch')
    source_material = bpy.data.materials['team_colour_varangian_cloak_red']
    before_slots = [(ob,index,slot.link,slot.material) for ob in bpy.data.objects if ob.type == 'MESH'
                    for index,slot in enumerate(ob.material_slots)
                    if not slot.material or not (slot.material.get('team_colour') or slot.material.get('lord_team_colour'))]
    require(any(mat and mat.name.startswith('Lord_R33_Purple_') for _,_,_,mat in before_slots), 'No purple protection')
    require(any(mat and mat.name == 'Lord_R34_Gold_Boot_Splints' for _,_,_,mat in before_slots), 'No gold protection')
    require('Lord_R25_Native_Cape_Replay' in bpy.data.objects and bpy.data.objects['Lord_R25_Native_Cape_Replay'].hide_render,
            'Original hidden cape is unexpectedly visible')
    with np.load(INPUT,allow_pickle=False) as data:
        faces, uv = data['faces'].copy(), data['uv'].copy()
    branches = {}
    triangle_receipts = {}
    checker = module(REPO/'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1/fixed_triangle_connectivity.py','probe_fixed')
    for label,path,count in [('R37',OLD,961),('R38',NEW,241)]:
        with np.load(path,allow_pickle=False) as data:
            require(data['positions'].shape == (count,3256,3) and np.isfinite(data['positions']).all(), 'Wrong actual raw bank')
            require(np.array_equal(data['faces'],faces) and np.array_equal(data['frames'],np.arange(count)), 'Raw mesh/clock changed')
            proof = checker.require_fixed_connectivity(data['triangles'],faces,label)
            require(np.all(data['triangle_connectivity_sha256'] == hashlib.sha256(checker.canonical_oriented_triangles(data['triangles']).tobytes()).hexdigest())
                    and np.array_equal(data['triangle_frames'],np.arange(count)), 'Actual fixed triangle proof missing')
            branches[label] = data['positions'][list(FRAMES)].copy()
            triangle_receipts[label] = dict(proof, actual_raw_samples_checked=count, source_sha256=sha(path))
    mesh = bpy.data.meshes.new('R38 exact raw diagnostic mesh')
    mesh.from_pydata(branches['R37'][0].tolist(),[],faces.tolist())
    mesh.materials.append(source_material)
    layer = mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',uv.ravel())
    for face in mesh.polygons:
        face.use_smooth = True
    mesh.update()
    cape = bpy.data.objects.new(CAPE,mesh)
    bpy.context.scene.collection.objects.link(cape)
    require(not cape.hide_render and not cape.hide_viewport, 'New raw diagnostic cape not visible')
    tri = cape.modifiers.new('R38 exact fixed diagonals','TRIANGULATE')
    tri.quad_method,tri.ngon_method,tri.keep_custom_normals = 'FIXED','CLIP',False
    solid = cape.modifiers.new('R38 exact 2mm cloth shell','SOLIDIFY')
    solid.thickness,solid.offset = .002,0
    sys.path[:0] = [str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'art/lord/varangian_base')]
    import gear_kit as gk
    import render_sprites as rs
    import game_team_tint
    pixel_guard = module(OLD_MEDIA/'pixel_guard.py','probe_pixel_guard')
    png_reader = module(OLD_MEDIA/'media_common.py','probe_png_reader')
    cloth_tint = module(OWN/'cloth_preview.py','probe_cloth_tint')
    cfg = json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg,8)
    lights = rs.setup_lights(cfg,cfg['lighting']['preset'])
    game_team_tint.apply(1)
    # Existing tint helper can touch the source team material. New cape DATA pointer
    # is restored to immutable source nodes; its only render tint is a private clone.
    mesh.materials[0] = source_material
    for slot in cape.material_slots:
        if slot.link == 'OBJECT':slot.material = source_material
        slot.link = 'DATA'
        require(slot.material is source_material,'New cape source material ownership restoration failed')
    team, token = cloth_tint.apply([CAPE],player=1)
    scene = bpy.context.scene
    preferences = bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type='CUDA';preferences.get_devices()
    names=[]
    for device in preferences.devices:
        device.use=device.type=='CUDA'
        if device.use:names.append(device.name)
    require(names and all('3080 Ti' in name for name in names),'Wrong/unavailable CUDA GPU')
    scene.cycles.device='GPU';scene.cycles.use_denoising=True;scene.cycles.denoiser='OPTIX';scene.cycles.denoising_use_gpu=True
    scene.cycles.seed=0;scene.cycles.use_animated_seed=False;scene.cycles.use_persistent_data=True
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.fps=60;scene.render.film_transparent=False
    scene.render.use_stamp=False;scene.render.use_stamp_filename=scene.render.use_stamp_frame=scene.render.use_stamp_camera=True
    source_files={'actor':str(SOURCE),'actor_sha256':sha(SOURCE),'R37_raw':str(OLD),'R37_raw_sha256':sha(OLD),
                  'R38_raw':str(NEW),'R38_raw_sha256':sha(NEW),'complete':str(COMPLETE),'complete_sha256':sha(COMPLETE),
                  'input':str(INPUT),'input_sha256':sha(INPUT),'freeze_sha256':sha(OWN/'FREEZE_V4.json')}
    intent=dict(source_files,source_native_samples={'R37':961,'R38':241},matched_actual_native_frames=list(FRAMES),
                actor_scene_frames=[240+f-120 for f in FRAMES],dimensions=list(SIZE),samples=8,views=VIEWS,
                camera_target=[0,-.04,1.02],ortho_scale=2.05,lights=lights,team=team,triangles=triangle_receipts,
                limitations='Four discrete phases per view only; fresh first cycle compared at same initial rest/clock. Not final settled walk, bounce, contact or author acceptance.',
                no_motion_filter=True,no_synthetic_closure=True,no_cloth_simulation=True,native_saves=0)
    intent=json.loads(json.dumps(intent))
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'intent.json').exists():require(json.loads((OUT/'intent.json').read_text())==intent,'Existing intent differs')
    else:write_new(OUT/'intent.json',intent)
    rows=[]
    for view,direction in VIEWS.items():
        target=Vector((0,-.04,1.02));camera=gk.ensure_camera('R38 probe '+view)
        camera.location=target+Vector(direction);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=2.05
        for frame in args.frames:
            for label in ('R37','R38'):
                path=OUT/f'{view}_{frame}_{label}.png';receipt=path.with_suffix('.json')
                if receipt.exists():
                    saved=json.loads(receipt.read_text());require(sha(path)==saved['sha256'],'Receipted PNG changed');rows.append(saved);continue
                require(not path.exists(),'Unreceipted PNG exists; preserve it')
                actor_frame=240+frame-120
                scene.frame_set(actor_frame);bpy.context.view_layer.update()
                values=branches[label][FRAMES.index(frame)]
                mesh.vertices.foreach_set('co',values.ravel());mesh.update();bpy.context.view_layer.update()
                actual=np.empty(3256*3,np.float32);mesh.vertices.foreach_get('co',actual)
                require(float(np.abs(actual.reshape(3256,3)-values).max())<1e-7,'Rendered mesh not actual native sample')
                for ob,index,link,mat in before_slots:
                    require(ob.material_slots[index].link==link and ob.material_slots[index].material is mat,'Purple/gold/fixed source material changed')
                flags=solid.show_viewport,solid.show_render;solid.show_viewport=solid.show_render=False
                evaluated=cape.evaluated_get(bpy.context.evaluated_depsgraph_get());derived=evaluated.to_mesh()
                try:
                    derived.calc_loop_triangles();triangles=np.empty(len(derived.loop_triangles)*3,np.int32);derived.loop_triangles.foreach_get('vertices',triangles)
                    checker.require_fixed_connectivity(triangles.reshape(-1,3),faces,'render '+label+str(frame))
                finally:evaluated.to_mesh_clear();solid.show_viewport,solid.show_render=flags
                gk.render_png(camera,path,SIZE)
                dimensions,metadata=png_reader.png_info(path)
                require(dimensions==SIZE and Path(metadata['File']).resolve()==SOURCE.resolve()
                        and int(metadata['Frame'])==actor_frame and metadata['Camera']==camera.name
                        and int(metadata['cycles.ViewLayer.samples'])==8,'PNG actual source/camera/phase provenance differs')
                pixels=pixel_guard.blender_png(path,SIZE)
                row=dict(path=str(path),sha256=sha(path),label=label,view=view,actual_native_frame=frame,actor_scene_frame=actor_frame,
                         intent_sha256=sha(OUT/'intent.json'),metadata=metadata,pixel_guard=pixels,native_saves=0)
                write_new(receipt,row);rows.append(row)
                print('R38 matched diagnostic rendered',view,frame,label,flush=True)
    cloth_tint.restore(token)
    for key,path in [('actor',SOURCE),('R37_raw',OLD),('R38_raw',NEW),('input',INPUT),('complete',COMPLETE)]:
        require(sha(path)==source_files[key+'_sha256'],'Authority bytes changed during read-only rendering')
    print('R38 requested discrete diagnostic complete',len(rows),'native saves0',flush=True)

if __name__=='__main__':main()
