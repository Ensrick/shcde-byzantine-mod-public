from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *
fit=load('r108_production_render',H.parent/'design_r93/fit.py')
VIEWS={'game':[-.7,1,-.7047458170621991],'quarter':[-.7,1,-.28],
       'front':[0,1,-.16],'right':[1,0,-.16],'back':[0,-1,-.16],'left':[-1,0,-.16]}
def run(stage,resume=False,styles=None):
    banks=json.loads((H/'banks_receipt.json').read_text());rows=[];seen=set()
    if styles is not None:banks={k:v for k,v in banks.items() if k in styles}
    if resume:
        rows=json.loads((H/(stage+'_progress.json')).read_text())
        for row in rows:
            assert a.g.sha(row['path'])==row['sha256'],'Existing verified render changed'
            style=row['preset'].split('_')[0];assert row['native_sha256']==banks[style]['scene_sha256']
            seen.add((row['preset'],row['view'],row['frame']))
        recorded={Path(row['path']).resolve() for row in rows};orphan=[];root=(O/stage).resolve()
        for file in root.rglob('*.png'):
            assert file.resolve().is_relative_to(root)
            if file.resolve() in recorded:continue
            folder=O/'unrecorded_frames';folder.mkdir(exist_ok=True);dest=folder/(file.parent.name+'_'+file.name);assert not dest.exists()
            digest=a.g.sha(file);file.rename(dest);orphan.append({'path':str(dest),'sha256':digest,'reason':'Unrecorded image interrupted between render and progress receipt; retained outside delivered sequence.'})
        write('resume_input_receipt.json',{'reused_verified_images':len(rows),'orphans_preserved':orphan,'operation':'Same source banks/cameras/materials/frame sampling; batch cameras per pose and do not overwrite existing verified frames.'})
    config=a.R/'art/hoplite/sprites/sprite_config.json'
    assert a.g.sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
    for style,bank in banks.items():
        assert a.g.sha(bank['scene'])==bank['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=bank['scene'])
        cam=fit.setup_render(8 if stage=='proofs' else 4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
        if stage.startswith('loops_gpu'):
            setup=load('r108_gpu_setup',H/'gpu_probe.py');devices=setup.enable_gpu();print('## matched production GPU',devices,flush=True)
        for ident,p in bank['presets'].items():
            folder=O/stage/ident
            if not resume:assert not folder.exists()
            folder.mkdir(parents=True,exist_ok=resume);activate(p)
            if stage=='proofs':
                f=69 if p['idle']=='look' else 73
                shots=[(v,f) for v in VIEWS]+[('grip',f)]
                if p['idle']=='look':shots += [('right',193),('grip',193)]
            else:
                step=4
                shots=[(v,f) for f in range(1,p['end'],step) for v in ['game','quarter']]
            for view,phase in shots:
                if (ident,view,phase) in seen:continue
                if phase!=s.frame_current or s.frame_subframe!=0:a.frame(phase)
                r=bpy.data.objects[a.ACTOR]
                profile=json.loads(r['cataphract_arm_guard_setup']);a.controls.validate(r,profile)
                axes=0
                for name in list(profile['controls'].values())+profile['originals']:
                    bone=r.pose.bones[name]
                    for constraint in bone.constraints:
                        if constraint.type!='LIMIT_ROTATION':continue
                        for j,axis in enumerate('xyz'):
                            if getattr(constraint,'use_limit_'+axis):
                                assert getattr(constraint,'min_'+axis)-2e-6<=bone.rotation_euler[j]<=getattr(constraint,'max_'+axis)+2e-6,('Raw request outside preserved native limits',ident,phase,name,axis)
                                axes+=1
                assert axes>=24
                before=np.array([b.matrix for b in r.pose.bones]);world=np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])
                horse_before=np.array([b.matrix for b in bpy.data.objects[a.HORSE].pose.bones])
                if view=='grip':
                    target=list((r.matrix_world@r.pose.bones['hand_r'].matrix).translation+Vector((0,0,.02)));direction=[1,.4,-.12];ortho=.65
                else:
                    target=[0,-.3,1.60 if p['loadout']=='lance' else 1.15];direction=VIEWS[view];ortho=4.5 if p['loadout']=='lance' else 3.35
                fit.old.gk.aim_camera(cam,target,direction,ortho)
                file=folder/(view+'_'+str(phase).zfill(3)+'.png');fit.old.gk.render_png(cam,file,(640,640) if stage=='proofs' else (416,416))
                bpy.context.view_layer.update()
                error=max(a.err(before,[b.matrix for b in r.pose.bones]),a.err(horse_before,[b.matrix for b in bpy.data.objects[a.HORSE].pose.bones]),a.err(world,[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]));assert error<2e-5,('Render changed actual native motion',ident,view,phase,error)
                rows.append({'preset':ident,'view':view,'frame':phase,'seconds':(phase-1)/40,'path':str(file),'sha256':a.g.sha(file),'render_pose_error':error,'raw_native_limb_request_axes_checked':axes,'camera':{'target':target,'direction':direction,'ortho_m':ortho},'native_sha256':bank['scene_sha256']})
                write(stage+'_progress.json',rows)
                print('## native idle preview',stage,ident,view,phase,flush=True)
    write(stage+'_render_receipt.json',{'images':rows,'production_lighting_sha256':a.g.sha(config),'native_fps':40,'loop_review_ms':{'relaxed':100,'attentive':100,'look':100},'author_review':'pending','installed':False})
if __name__=='__main__':
    stage=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proofs';assert stage in ['proofs','loops','loops_gpu'];run(stage)
