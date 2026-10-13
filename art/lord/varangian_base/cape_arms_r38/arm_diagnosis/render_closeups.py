"""Diagnostic-only source closeups, no save; original production PBR/light/tint."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
from mathutils import Vector

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
SOURCE = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/uniform_v1/Lord_R37_Cloaked_Walk.blend')
EXPECTED = 'cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092'
OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/source_closeups_v1')
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    assert Path(bpy.data.filepath).resolve() == SOURCE.resolve() and sha(SOURCE) == EXPECTED
    OUT.mkdir(parents=True, exist_ok=False)
    dependencies = ['art/tools/gear_kit.py', 'art/hoplite/sprites/render_sprites.py',
                    'art/hoplite/sprites/sprite_config.json', 'art/tools/game_team_tint.py']
    # Locate the repository's current tint helper without importing a builder.
    tint = next(p for p in [REPO/'art/tools/game_team_tint.py',
                            REPO/'art/lord/varangian_base/game_team_tint.py',
                            REPO/'art/hoplite/sprites/game_team_tint.py'] if p.is_file())
    dependencies[-1] = str(tint.relative_to(REPO)).replace('\\','/')
    deps = {p: sha(REPO/p) for p in dependencies}
    sys.path[:0] = [str(REPO/'art/tools'), str(REPO/'art/hoplite/sprites'),
                   str(REPO/'art/lord/varangian_base')]
    import gear_kit as gk
    import render_sprites as rs
    import game_team_tint
    scene = bpy.context.scene
    protected = [(o, i, s.link, s.material) for o in bpy.data.objects if o.type=='MESH'
                 for i,s in enumerate(o.material_slots)
                 if not s.material or not (s.material.get('team_colour') or s.material.get('lord_team_colour'))]
    cfg = json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text())
    rs.setup_render(cfg, 8)
    lights = rs.setup_lights(cfg, cfg['lighting']['preset'])
    pref = bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type = 'CUDA'; pref.get_devices()
    for device in pref.devices: device.use = device.type=='CUDA'
    assert any(d.use and '3080 Ti' in d.name for d in pref.devices)
    scene.cycles.device = 'GPU'; scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPTIX'; scene.cycles.denoising_use_gpu = True
    scene.cycles.seed = 0; scene.cycles.use_animated_seed = False
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
    scene.render.film_transparent = False
    game_team_tint.apply(1)
    for ob,i,link,mat in protected:
        ob.material_slots[i].link=link
        ob.material_slots[i].material=mat
    cape = bpy.data.objects['Lord_R37_Native_Cape_Replay']
    assert not cape.hide_render
    cape.hide_render = True  # Diagnostic exposure only, never saved.
    target = Vector((0,-.08,1.28))
    views = {'front': (0,-4,.08), 'quarter': (3,-4,.08),
             'right_quarter': (-3,-4,.08), 'left_side': (4,0,.08),
             'right_side': (-4,0,.08), 'rear': (0,4,.08)}
    files=[]
    for view,direction in views.items():
        cam=gk.ensure_camera('R38 arm diagnosis '+view)
        cam.location=target+Vector(direction)
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=1.1
        scene.frame_set(240); bpy.context.view_layer.update()
        path=OUT/(view+'_240.png')
        gk.render_png(cam,path,(1080,1080))
        for ob,i,link,mat in protected:
            assert ob.material_slots[i].link==link and ob.material_slots[i].material is mat
        files.append({'path':str(path),'sha256':sha(path),'view':view,'frame':240,
                      'camera_direction':list(direction),'target':list(target),'ortho_scale':1.1})
        print('## R38 source arm closeup',view,flush=True)
    assert sha(SOURCE)==EXPECTED and all(sha(REPO/p)==digest for p,digest in deps.items())
    report={'status':'SOURCE ARM DIAGNOSTICS; ORIGINAL CAPE HIDDEN IN DISPOSABLE MEMORY ONLY',
            'source':str(SOURCE),'source_sha256':EXPECTED,'recipe_sha256':sha(__file__),
            'dependencies':deps,'images':files,'cycles_samples':8,'lights':lights,
            'native_saves':0,'protected_fixed_material_slots':len(protected),
            'limits':'Six production PBR/light/tint stills at scene240. Native source pose and armor untouched. Cape hidden only to expose the complete shoulder-to-hand chain; full action geometry is in separate121-frame captures. Stills cannot establish moving visibility or physical clearance, and no author approval is claimed.'}
    (OUT/'render.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

if __name__=='__main__': main()
