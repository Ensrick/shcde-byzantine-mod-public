"""Render frozen approved scenes directly to pixels; no rig edits or scene saves.

The game consumes the rendered atlas, so no 66/70-bone retarget is performed.
Only neutral team textures and camera/render configuration change in memory.
"""
import argparse, ast, hashlib, json, math, sys
from pathlib import Path
import bpy
import numpy as np

REPO=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(REPO/'art/tools'), str(REPO/'art/hoplite/sprites')]
import anim_cookbook as ac
import render_sprites as rs

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def load_defs():
    path=REPO/'runtime/preview/tools/render_identity_sprites.py'
    tree=ast.parse(path.read_text())
    names={'render_collections','rendered_meshes','Geometry','emission'}
    defs=ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names],type_ignores=[])
    exec(compile(defs,str(path),'exec'),globals())

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--group',required=True);ap.add_argument('--smoke',action='store_true')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    plan=json.loads((Path(__file__).parent/'plan.json').read_text())
    group=next(g for g in plan['groups'] if g['name']==args.group)
    source=Path(group['scene']);assert sha(source)==group['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene=bpy.context.scene
    action=bpy.data.actions[group['action']]
    rigs=[o for o in scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action==action]
    if not rigs:
        rigs=[o for o in scene.objects if o.type=='ARMATURE' and any(m.type=='ARMATURE' and m.object==o for obj in scene.objects if obj.type=='MESH' and not obj.hide_render for m in obj.modifiers)]
    assert len(rigs)==1,[o.name for o in rigs]
    ac.play(rigs[0],action)
    cfgpath=REPO/'art/hoplite/sprites/sprite_config.json';cfg=json.loads(cfgpath.read_text())
    rs.setup_render(cfg,16);scene.render.use_motion_blur=False;scene.render.use_border=False
    bpy.context.view_layer.material_override=None
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='CUDA';pref.get_devices()
    for device in pref.devices:device.use=device.type=='CUDA'
    assert any(d.use for d in pref.devices)
    scene.cycles.device='GPU'
    cam=rs.Camera(cfg);lighting=rs.setup_lights(cfg,cfg['lighting']['preset'])
    bpy.data.objects['Ground'].hide_render=True
    load_defs()
    class ActiveGeometry(Geometry):
        def meshes(self):
            objs=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and any(c in self.collections for c in o.users_collection)]
            return objs,[o for o in objs if not any(o.name.startswith(e) for e in self.exclude)]
    geo=ActiveGeometry(cfg,cam,('Vanguard_Javelin','Vanguard_Death_Javelin','Vanguard_Death_Spare','Vanguard_Death_Blood'))
    visible,_=geo.meshes()
    materials={m for o in visible for m in o.data.materials if m}
    # R69's saved library dropped unused neutral images while retaining their
    # R13 names and red sample versions. Recover the exact authored neutral
    # images from the protected R49 scene, not a new greyscale conversion.
    missing={m.get('team_images',{}).get('neutral') for m in materials if m.get('team_colour')}
    missing={name for name in missing if name and name not in bpy.data.images}
    texture_source=None
    if missing:
        tm=json.loads((REPO/'art/vanguard/animation_review/approved_guard_thrust_r49/manifest.json').read_text())
        assert sha(tm['scene'])==tm['sha256']
        sample_names={m.get('team_images',{}).get('sample') for m in materials if m.get('team_colour')}
        names=sorted(missing|sample_names)
        originals={name:bpy.data.images[name] for name in sample_names}
        with bpy.data.libraries.load(tm['scene'],link=False) as (available,dest):
            assert set(names).issubset(set(available.images)),names
            dest.images=names
        for name,donor in zip(names,dest.images):
            if name not in originals:continue
            original=originals[name];assert original.size[:]==donor.size[:]
            before=np.empty(len(original.pixels),np.float32);after=np.empty(len(donor.pixels),np.float32)
            original.pixels.foreach_get(before);donor.pixels.foreach_get(after)
            assert np.array_equal(before,after),(name,'R69/R49 sample texture differs')
        assert all(name in bpy.data.images for name in missing)
        texture_source={'scene':tm['scene'],'sha256':tm['sha256'],'images':sorted(missing)}
    teams=[]
    for mat in materials:
        if not mat.get('team_colour'):continue
        neutral=mat.get('team_images',{}).get('neutral')
        assert neutral and neutral in bpy.data.images,(mat.name,'missing neutral texture')
        tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
        tex.image=bpy.data.images[neutral]
        teams.append({'material':mat.name,'strength':float(mat.get('team_mask_strength',.94)),'neutral':neutral})
    assert teams
    root=Path(plan['output']);out=root/'raw'/group['name'];out.mkdir(parents=True,exist_ok=True)
    table=bpy.data.objects['Shared_Humanoid_Height']
    rows=[];samples=group['samples']
    if args.smoke:samples=samples[:1]
    for phase,frame in enumerate(samples):
        scene.frame_set(math.floor(frame),subframe=frame%1)
        for facing in range(8):
            table.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
            key=f'p{phase:03d}_d{facing}';rec=geo.frame(key,out)
            assert rec['rendered_objects']>10 and rec['shadow_triangles']>0
            a,b,c,d=rec['bounds_px'];assert min(a,b)>2 and max(c,d)<382,(key,rec)
            image=out/(key+'.png')
            if not image.exists():
                scene.render.filepath=str(image);bpy.ops.render.render(write_still=True)
            rows.append({'key':key,'phase':phase,'facing':facing,'source_frame':frame,'slot':f"body_skirmisher-{group['first']+phase*8+facing}",'alt':False,'image':image.name,'raw_mask':key+'_raw_m.png','shadow':key+'.shadow.npz',**rec})
        print(f"R122 {group['name']} beauty {phase+1}/{len(samples)}",flush=True)
    # Separate pass avoids rebuilding two shader sets for every single frame.
    saved=[]
    for obj in visible:
        mats=list(obj.data.materials);saved.append((obj,mats))
        obj.data.materials.clear()
        for mat in mats or [None]:
            strength=float(mat.get('team_mask_strength',.94)) if mat and mat.get('team_colour') else 0
            obj.data.materials.append(emission('R122Mask_'+str(strength),(strength,0,0,1)))
    scene.view_settings.view_transform='Raw';scene.view_settings.look='None'
    for rec in rows:
        scene.frame_set(math.floor(rec['source_frame']),subframe=rec['source_frame']%1)
        table.rotation_euler.z=math.radians((3-rec['facing'])*45);bpy.context.view_layer.update()
        dest=out/rec['raw_mask']
        if not dest.exists():
            scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
        if rec['facing']==7:print(f"R122 {group['name']} mask {rec['phase']+1}/{len(samples)}",flush=True)
    for obj,mats in saved:
        obj.data.materials.clear()
        for mat in mats:obj.data.materials.append(mat)
    receipt={'schema':'preview_unit_raw/1','unit':'Vanguard','file':'body_skirmisher','block':group['name'],'camera':cam.info(),'lighting':lighting,'shadow':cfg['shadow'],'mask':cfg['mask'],'atlas_pixels_per_unit':64,'frames':rows,'source':group,'team_materials':teams,'texture_recovery':texture_source,'config_sha256':sha(cfgpath),'samples':16,'device':'CUDA','limits':'Frozen approved source rendered directly. No native-rig retarget, joint changes or scene save.'}
    (out/'frames.json').write_text(json.dumps(receipt,indent=2)+'\n')
    assert sha(source)==group['sha256']
    print('R122 complete',group['name'],len(rows),flush=True)

main()
