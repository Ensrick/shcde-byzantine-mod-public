"""Original native solve prefix, one bending delta,130 genuine steps; no save."""
import ast,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
OWN=Path(__file__).resolve().parent;V2=OWN.parent/'cape_inspection_r40_v2'
sys.path.insert(0,str(V2))
from case_common import c,PIPE
import native_common as n
from material_readback import verify as material_readback
path=OWN.parent/'cape_shell_probe_r40/probe.py'
spec=importlib.util.spec_from_file_location('_r40_readonly_shell_helpers',path);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
generic,shell_map=helper.generic,helper.shell_map
meta=None;began=None;before=None

def finish(out,cape,raw,clock,data,visible,rigs,actor_hashes,profile,actual,cloth):
    scene=bpy.context.scene;authority=c.read(meta['authority'])
    c.require(len(raw)==len(actor_hashes)==130 and len(clock)==406,'Not exact bounded130/406 clock')
    c.require(all(h==authority['hashes'][int(p)] for h,p in zip(actor_hashes,clock[:130])),'Partial actual source actor mismatch')
    expected=dict(c.read(meta['solve_freeze'])['profile']);expected['bending_stiffness']=.012
    c.require(profile==expected and abs(cloth.settings.bending_stiffness-.012)<1e-8,'Actual one bending delta differs')
    c.require(abs(cloth.collision_settings.self_distance_min-.002)<1e-8,'Original2mm self distance changed')
    np.savez_compressed(out/'raw130.npz',positions=np.asarray(raw),frames=np.arange(130),binding_phase=clock[:130],pins=data['pins'],triangles=data['triangles'])
    c.write(out/'ACTUAL_130_ACTOR_PHASES.json',{'source_sha256':meta['source_sha256'],'frames':list(range(130)),
        'binding_phase':clock[:130].tolist(),'hashes':actor_hashes,'all_actual_steps_checked':True})
    function=next(x for x in ast.parse((PIPE/'audit_saved.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='actual_self')
    namespace={'BVHTree':BVHTree,'np':np,'generic':generic,'c':c}
    exec(compile(ast.Module(body=[function],type_ignores=[]),str(PIPE/'audit_saved.py'),'exec'),namespace)
    solid=cape.modifiers.new('Diagnostic exact two millimetre wool','SOLIDIFY');solid.thickness=.002;solid.offset=0
    rows=[]
    for frame in (120,129):
        scene.frame_set(frame);bpy.context.view_layer.update()
        c.require(n.actor_hash(visible,rigs)==authority['hashes'][int(clock[frame])],'Actual diagnostic actor differs')
        solid.show_viewport=solid.show_render=False;bpy.context.view_layer.update();mid,mt=n.gk.world_mesh(cape)
        c.require(np.max(np.linalg.norm(mid-raw[frame],axis=1))<1e-7,'Native cached diagnostic phase differs from raw')
        solid.show_viewport=solid.show_render=True;bpy.context.view_layer.update();world,tris=n.gk.world_mesh(cape)
        c.require(world.shape==(2826,3) and tris.shape==(5648,3),'Actual complete2mm shell missing')
        source_map,source_faces,map_error=shell_map.solidify_source_map(world,tris,mid,data['faces'])
        measured=namespace['actual_self'](world,tris,source_map)
        body_counts={}
        for name in visible:
            v,t=n.gk.world_mesh(bpy.data.objects[name])
            if len(v)==len(t)==0:
                c.require(name in ('Male_Peasant_Feet','Varangian_Armour_Torso'),'Unexpected empty target');continue
            pairs,_=n.contact.bounded_crossings(world[tris],v[t]);body_counts[name]=len(pairs)
        p=out/('shell_'+str(frame)+'.npz')
        np.savez_compressed(p,world=world,triangles=tris,raw_mid=mid,raw_triangles=mt,source_map=source_map,source_faces=source_faces,self_pairs=np.asarray(measured['crossing_pairs'],np.int32))
        rows.append({'native_frame':frame,'body_frame':int(clock[frame]),'body_surface_counts':body_counts,'total_body_crossings':sum(body_counts.values()),
            'self':measured,'arrays_sha256':c.sha(p),'mapping_error_m':map_error})
    scene.frame_set(0);bpy.context.view_layer.update();material_readback()
    c.require(n.actor_hash(visible,rigs)==authority['hashes'][0] and helper.seal(visible,rigs)==before,'Diagnostic actor/material/constraint seal changed')
    c.verify_files(meta['files_sha256']);c.require(time.monotonic()-began<600,'Partial native work600s exceeded')
    result={'status':'COMPLETE_PARTIAL_TRIAL_NO_PROMOTION','delta':{'bending_stiffness':[.006,.012]},'source_sha256':meta['source_sha256'],
        'original_solve_freeze_sha256':c.sha(meta['solve_freeze']),'native_samples':130,'planned_clock_samples':406,'actual_130_source_hashes_exact':True,
        'actual_bending_stiffness':cloth.settings.bending_stiffness,'actual_self_distance_min':cloth.collision_settings.self_distance_min,
        'actual_other_profile_values':actual,'native_saves':0,'native_solves':1,'partial_solve_only':True,'native_renders':0,'rows':rows,
        'raw_sha256':c.sha(out/'raw130.npz'),'actual_actor_phase_sha256':c.sha(out/'ACTUAL_130_ACTOR_PHASES.json'),
        'source_hash_unchanged':c.sha(meta['source'])==meta['source_sha256'],'elapsed_seconds':time.monotonic()-began,
        'limits':'Only130 genuine native steps and actual120/129 full-shell body/self observations. No candidate/save/full-action/static recapture/pixels/export/author certificate.'}
    c.write(out/'TRIAL_RESULT.json',result);print('R40 partial bending trial complete',[(x['total_body_crossings'],x['self']['count']) for x in rows],flush=True)

def main():
    global meta,began,before
    began=time.monotonic();fp=Path(sys.argv[-1]);entry_sha=c.sha(fp);meta=c.read(fp);c.verify_files(meta['files_sha256'])
    c.require(meta['delta']=={'bending_stiffness':[.006,.012]} and c.sha(bpy.data.filepath)==meta['source_sha256'],'Wrong trial/source')
    material_readback();a=c.read(meta['authority']);bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    c.require(n.actor_hash(a['visible'],a['rigs'])==a['hashes'][0],'Wrong actual source entry')
    before=helper.seal(a['visible'],a['rigs'])
    text=(PIPE/'solve_native.py').read_text(encoding='utf-8')
    edits={
        "    out = Path(freeze['native_out']); out.mkdir(parents=True, exist_ok=False)":"    out = Path(_trial_out); out.mkdir(parents=True, exist_ok=False)",
        "        profile = freeze['profile']":"        profile = dict(freeze['profile'], bending_stiffness=.012)",
        "        c.require(not any(n.differences(source_signature, n.signature()).values()), 'Actual source differs from prepared captured schema')":"        c.require(n.actor_hash(visible, rigs) == authority['hashes'][0], 'Actual partial entry actor differs; no repeated full static capture')",
        '        for phase in range(duration + 1):':'        for phase in range(10):',
        "        for frame in range(freeze['warmup'], min(final, freeze['warmup'] + duration) + 1):":"        for frame in range(120, 130):",
        '        for frame in range(final + 1):':'        for frame in range(130):',
        '        if selected is None:':'        _finish(out,cape,raw,clock,data,visible,rigs,simulated_actor_hashes,profile,actual,cloth)\n        return\n        if selected is None:',
    }
    # The source has later full-save phase loops too. Replace only the first
    # preflight fullphase loop; all code after the diagnostic return is unreachable.
    for old,new in edits.items():
        count=text.count(old);c.require(count==(2 if old=='        for phase in range(duration + 1):' else 1),'Original partial adaptation anchor differs:'+old)
        text=text.replace(old,new,1)
    old_argv=list(sys.argv)
    try:
        sys.argv[-1]=meta['solve_freeze']
        exec(compile(text,str(PIPE/'solve_native.py'),'exec'),{'__file__':str(PIPE/'solve_native.py'),'__name__':'__main__','_trial_out':meta['out'],'_finish':finish})
    finally:sys.argv[:]=old_argv
    c.require(c.sha(fp)==entry_sha,'Trial freeze drift')
if __name__=='__main__':main()
