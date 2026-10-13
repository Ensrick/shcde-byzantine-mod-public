"""Actual original-speed three-view carry walk, immutable Arm V2 actor, cape absent."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN))
from media_common import *
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
import pixel_guard
import importlib.util
spec=importlib.util.spec_from_file_location('arm_png_info',OWN.parent/'pattern_media/media_common.py')
png_reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(png_reader)

def main():
    freeze=guard();require(Path(bpy.data.filepath).resolve()==SOURCE.resolve(),'Wrong source actor loaded')
    actor=read_json(ACTOR_PHASES);require(actor['source_sha256']==SOURCE_SHA,'Actor phase/source hash differs')
    rigs=sorted(ob.name for ob in bpy.data.objects if ob.type=='ARMATURE')
    def actor_hash():
        h=hashlib.sha256()
        for name in actor['visible']:
            v,t=gk.world_mesh(bpy.data.objects[name]);h.update(name.encode());h.update(v.tobytes());h.update(t.tobytes())
        for name in rigs:
            ob=bpy.data.objects[name];h.update(name.encode());h.update(np.asarray(ob.matrix_world).tobytes())
            for bone in ob.pose.bones:h.update(bone.name.encode());h.update(np.asarray(bone.matrix).tobytes())
        return h.hexdigest()
    scene=bpy.context.scene
    # The immutable source and this actual rendered pose are checked before the
    # first proof image. Every captured pose is rechecked; full121phase receipt
    # is required at completion rather than delaying the first visible proof.
    scene.frame_set(240);bpy.context.view_layer.update();require(actor_hash()==actor['hashes'][0],'Original initial carry pose changed')
    caps=[ob for ob in bpy.data.objects if ob.type=='MESH' and any(word in ob.name.lower() for word in ('cape','cloak'))]
    require(caps,'No explicit original cape inventory')
    cape_visibility=[{'name':ob.name,'source_hide_render':ob.hide_render} for ob in caps]
    for ob in caps:ob.hide_render=True
    protected=[(ob,i,slot.link,slot.material) for ob in bpy.data.objects if ob.type=='MESH' for i,slot in enumerate(ob.material_slots)
               if not slot.material or not (slot.material.get('team_colour') or slot.material.get('lord_team_colour'))]
    require(any(mat and mat.name.startswith('Lord_R33_Purple_') for _,_,_,mat in protected),'Purple check empty')
    require(any(mat and mat.name=='Lord_R34_Gold_Boot_Splints' for _,_,_,mat in protected),'Gold check empty')
    cfg=read_json(REPO/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,8);lights=rs.setup_lights(cfg,cfg['lighting']['preset'])
    game_team_tint.apply(1)
    preferences=bpy.context.preferences.addons['cycles'].preferences;preferences.compute_device_type='CUDA';preferences.get_devices()
    devices=[]
    for device in preferences.devices:
        device.use=device.type=='CUDA'
        if device.use:devices.append(device.name)
    require(devices and all('3080 Ti' in name for name in devices),'Expected CUDA GPU unavailable')
    scene.cycles.device='GPU';scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.cycles.denoiser='OPTIX';scene.cycles.denoising_use_gpu=True
    scene.cycles.seed=0;scene.cycles.use_animated_seed=False;scene.cycles.use_persistent_data=True
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.fps=60;scene.render.film_transparent=False
    scene.render.use_stamp=False;scene.render.use_stamp_filename=scene.render.use_stamp_frame=scene.render.use_stamp_camera=True
    ROOT.mkdir(parents=True,exist_ok=True)
    target=Vector((0,-.04,1.02))
    intent={'source':str(SOURCE),'source_sha256':SOURCE_SHA,'actor_phase_sha256':sha(ACTOR_PHASES),'freeze_sha256':sha(OWN/'FREEZE.json'),
            'frames':list(FRAMES),'fps':FPS,'seconds':SECONDS,'dimensions':list(SIZE),'samples':8,'views':VIEWS,
            'target':list(target),'ortho_scale':2.05,'lights':lights,'cape_visibility':cape_visibility,
            'protected_fixed_material_slots':len(protected),'source_actor_phase_policy':'Exact original hash at every capture; full121phase receipt required before final package','native_saves':0,'native_solves':0}
    intent=json.loads(json.dumps(intent))
    if (ROOT/'intent.json').exists():require(read_json(ROOT/'intent.json')==intent,'Resume intent changed')
    else:write_new(ROOT/'intent.json',intent)
    for view,direction in VIEWS.items():
        folder=ROOT/view;folder.mkdir(exist_ok=True);camera=gk.ensure_camera('R38 Arm '+view)
        camera.location=target+Vector(direction);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=2.05
        rows=[]
        for index,frame in enumerate(FRAMES):
            path=folder/f'{index:03d}.png';receipt=path.with_suffix('.json')
            if receipt.exists():
                row=read_json(receipt);require(sha(path)==row['sha256'] and row['intent_sha256']==sha(ROOT/'intent.json'),'Existing image receipt drift')
                rows.append(row);continue
            require(not path.exists(),'Unreceipted image preserved; never overwrite')
            scene.frame_set(frame);bpy.context.view_layer.update();require(actor_hash()==actor['hashes'][frame-240],'Rendered source pose changed')
            for ob,i,link,mat in protected:
                slot=ob.material_slots[i];require(slot.link==link and slot.material is mat,'Protected fixed material slot changed')
            require(all(ob.hide_render for ob in caps),'Cape became visible in capeless review')
            gk.render_png(camera,path,SIZE)
            dimensions,meta=png_reader.png_info(path)
            require(dimensions==SIZE and Path(meta['File']).resolve()==SOURCE.resolve() and int(meta['Frame'])==frame
                    and meta['Camera']==camera.name and int(meta['cycles.ViewLayer.samples'])==8,'PNG provenance mismatch')
            pixels=pixel_guard.blender_png(path,SIZE)
            row={'path':str(path),'sha256':sha(path),'intent_sha256':sha(ROOT/'intent.json'),'view':view,'scene_frame':frame,'metadata':meta,
                 'pixel_guard':pixels,'source_actor_hash':actor['hashes'][frame-240],'native_saves':0,'native_solves':0,'cape_absent':True}
            write_new(receipt,row);rows.append(row)
            print('R38 ARM',view,index+1,'/60',flush=True)
        require(len(rows)==60,'Incomplete source frame bank')
        if not (folder/'render.json').exists():write_new(folder/'render.json',{'intent_sha256':sha(ROOT/'intent.json'),'view':view,'images':rows,'native_saves':0,'native_solves':0})
        guard()
    for i in range(121):
        scene.frame_set(240+i);bpy.context.view_layer.update();require(actor_hash()==actor['hashes'][i],'Original source carry changed '+str(i))
    write_new(ROOT/'BODY_PHASES.json',{'status':'All121originalsource phases exact after complete capture','source_sha256':SOURCE_SHA,'phase_receipt_sha256':sha(ACTOR_PHASES),'source_actor_phases_checked':121,'native_saves':0,'native_solves':0})
    guard();print('R38 capeless ArmV2 complete180 source frames',flush=True)

if __name__=='__main__':main()
