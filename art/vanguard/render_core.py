"""Render one Vanguard core item: all review frames and one timed MP4."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_common as c
import gear_kit as gk

state = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'walk'
assert state in ('walk', 'run', 'idle', 'deaths')
# With art/vanguard/gear/use_gear.py run first (the author's models), the kits are the javelin counts
# (gear/kits.py: 3, 2, 1 and the sword at 0) and the deaths come in all four; without it, Sol's two kits.
vg = sys.modules.get('vanguard_gear')
if vg:
    import kits
KITS = kits.KITS if vg else {'javelin': 3, 'sword': 0}
scene = c.bpy.context.scene
review = c.HERE / 'review'
work = c.HERE / '_work' / state
review.mkdir(exist_ok=True)
work.mkdir(parents=True, exist_ok=True)
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.film_transparent = False
scene.display.render_aa = '8'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'TEXTURE'
sh.show_shadows = True
sh.show_cavity = False
sh.show_object_outline = False
sh.show_specular_highlight = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.world.color = (0.25,0.26,0.28)
ground = c.bpy.data.objects.get('Ground')
if ground: ground.hide_render = True


def camera(view, ortho, ppm):
    c.ROOT.rotation_euler.z = math.radians(90 if view == 'g1' else 0)
    if view == '3q':
        cam = gk.three_quarter_camera(name='Vanguard_Core_3Q')
        gk.aim_camera(cam, (0,-0.20,1.12), (2.7,5.0,-0.85), ortho)
    else:
        cam = gk.game_camera(name='Vanguard_Core_Game')
        e = math.radians(30)
        gk.aim_camera(cam, (0,-0.20,1.12), (0,math.cos(e),-math.sin(e)), ortho)
    size = (2*round(ortho*ppm/2), 2*round(2.65*ppm/2))
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = size
    return cam, size


def select_action(kind, kit):
    base = 'javelin' if KITS[kit] else 'sword'
    name = f'Vanguard_{kind.capitalize()}_{base.capitalize()}'
    c.ac.play(c.RIG,c.bpy.data.actions[name])
    if base == 'javelin':
        c.ac.play(c.JAVELIN,c.bpy.data.actions[name+'_Javelin_Path'])
    if vg:
        kits.show(KITS[kit])
    else:
        c.gear(kit)


def movie(paths, sizes, counts):
    out = review / f'{state}_game_timing_40fps.mp4'
    c.backup(out)
    seq = c.bpy.data.scenes.new('Vanguard_'+state+'_Sequence')
    ed = seq.sequence_editor_create()
    t = 1
    for path, n in zip(paths, counts):
        strip = ed.strips.new_image(f's{t}',path,channel=1,frame_start=t)
        strip.frame_final_duration = n
        t += n
    r = seq.render
    r.resolution_x,r.resolution_y,r.resolution_percentage = sizes[0],sizes[1],100
    r.fps,r.fps_base = 40,1.0
    r.use_sequencer,r.use_compositing = True,False
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format,r.ffmpeg.codec = 'MPEG4','H264'
    r.ffmpeg.constant_rate_factor,r.ffmpeg.ffmpeg_preset = 'HIGH','GOOD'
    seq.frame_start,seq.frame_end = 1,t-1
    r.filepath = str(out)
    c.bpy.ops.render.render(animation=True,scene=seq.name)
    c.bpy.data.scenes.remove(seq)
    clip = c.bpy.data.movieclips.load(str(out))
    assert clip.frame_duration == t-1 and tuple(clip.size) == sizes
    c.bpy.data.movieclips.remove(clip)
    return str(out),t-1


manifest = {'state':state,'fps':40,'kits':{}}
movie_paths,movie_counts = [],[]
if state in ('walk','run','idle'):
    keys = [1,5,9,13,17,21,25,29] if state=='idle' else [1,7,13,19,25,31]
    duration = (5,) if state=='idle' else ((2,1) if state == 'walk' else (1,1))
    repeats = 1 if state=='idle' else 2
    for kit in KITS:
        select_action(state,kit)
        views = {'3q':{},'g1':{},'g3':{}}
        outdir = work / kit
        outdir.mkdir(exist_ok=True)
        cam,size = camera('3q',4.1,130.0)
        allpaths = []
        for frame in range(1,33):
            scene.frame_set(frame)
            path = outdir / f'3q_{frame:02d}.png'
            c.backup(path)
            gk.render_png(cam,path,size)
            allpaths.append(str(path))
            if frame in keys: views['3q'][str(frame)] = str(path)
        for view in ('g1','g3'):
            cam,game_size = camera(view,4.1,57.37)
            for frame in keys:
                scene.frame_set(frame)
                path = outdir / f'{view}_{frame:02d}.png'
                c.backup(path)
                gk.render_png(cam,path,game_size)
                views[view][str(frame)] = str(path)
        for repeat in range(repeats):
            for frame,path in enumerate(allpaths,1):
                movie_paths.append(path)
                movie_counts.append(duration[(frame-1)%len(duration)])
        manifest['kits'][kit] = {'keys':keys,'views':views,'updates_primary_x':list(duration),
                                 'movie_frames':sum(duration)*32//len(duration)*repeats}
else:
    report = json.loads((c.HERE/'deaths_report.json').read_text('utf8'))
    keys = [1,4,7,10,14,18,22,24]
    manifest['kinds'] = {}
    copies={key:c.bpy.data.objects['Vanguard_Death_'+key.capitalize()]
            for key in ('shield','sword','javelin','spare_b','spare_c')}
    arrow=c.bpy.data.objects['Vanguard_Death_Arrow']
    blood=c.bpy.data.objects['Vanguard_Death_Blood']
    for obj in (c.SHIELD,c.SWORD,c.JAVELIN,*c.SPARES):obj.hide_render=True
    groups=([(kind,kit) for kit in KITS for kind in ('arrow','back','forward')] if vg else
            [(kind,None) for kind in ('arrow','back','forward')])
    for kind,kit in groups:
        spec=kits.death(kind,kit) if vg else report['kinds'][kind]
        group=f'{kind}_{kit}' if vg else kind
        c.ac.play(c.RIG,c.bpy.data.actions[spec['action']])
        for obj in copies.values():obj.hide_render=True
        for key,action_name in (spec['props'] if vg else spec['prop_actions']).items():
            c.ac.play(copies[key],c.bpy.data.actions[action_name])
            copies[key].hide_render=False
        arrow.hide_render=kind!='arrow'
        blood.location=spec['blood_at']
        outdir=work/group
        outdir.mkdir(exist_ok=True)
        views={'3q':{},'g1':{},'g3':{}}
        cam,size=camera('3q',4.4,130.0)
        allpaths=[]
        for frame in range(1,25):
            scene.frame_set(frame)
            blood.hide_render=frame<22
            blood.scale=(0.55+0.225*max(0,frame-22),)*3
            path=outdir/f'3q_{frame:02d}.png'
            c.backup(path)
            gk.render_png(cam,path,size)
            allpaths.append(str(path))
            if frame in keys:views['3q'][str(frame)]=str(path)
        for view in ('g1','g3'):
            cam,game_size=camera(view,4.4,57.37)
            for frame in keys:
                scene.frame_set(frame)
                blood.hide_render=frame<22
                blood.scale=(0.55+0.225*max(0,frame-22),)*3
                path=outdir/f'{view}_{frame:02d}.png'
                c.backup(path)
                gk.render_png(cam,path,game_size)
                views[view][str(frame)]=str(path)
        for frame,path in enumerate(allpaths,1):
            movie_paths.append(path)
            movie_counts.append(12 if frame==24 else 3)
        manifest['kinds'][group]={'keys':keys,'views':views,'movie_frames':81,
                                  'slots':spec['slots'],'kit':spec['kit']}
path,frames = movie(movie_paths,size,movie_counts)
manifest['movie'] = path
manifest['movie_frames'] = frames
out = work / 'review_manifest.json'
c.backup(out)
out.write_text(json.dumps(manifest,indent=2),encoding='utf8')
print('REVIEW',state,path,frames,out)
