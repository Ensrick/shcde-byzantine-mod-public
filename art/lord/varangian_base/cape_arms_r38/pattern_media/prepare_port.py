"""Prepare a distinct R38 production-media fork; old frozen R37 modules untouched."""
from pathlib import Path
import hashlib,json,ast

OWN=Path(__file__).resolve().parent
REPO=OWN.parents[4]
OLD=OWN.parent.parent/'walk_cloak_r37/media_uniform_v1'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
mapping={}
for name in ('media_common.py','cloth_preview.py','render.py','video_io.py','package_video.py','compose_overview.py','pixel_guard.py'):
    source=OLD/name;text=source.read_text()
    text=text.replace('R37','R38').replace('r37','r38').replace('NATIVE_QUADS','NATIVE_FACES').replace('native_quads','native_faces')
    text=text.replace('media_uniform_v1','media_pattern_v1')
    if name=='media_common.py':
        text=text.replace('REPO = OWN.parents[4]','REPO = OWN.parents[4]')
        text=text.replace("ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r38')","ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38')")
        text=text.replace("BANK_ROOT = Path('D:/CodexArtWork/Lord_Cloak_Weight_R38')","BANK_ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/pattern_media')")
        start=text.index('OUT = Path(os.environ');end=text.index('\nCANDIDATE =',start)
        text=text[:start]+"OUT = BANK_ROOT / 'review'"+text[end:]
        text=text.replace("ROOT / 'uniform_v1/Lord_R38_Cloaked_Walk.blend'","ROOT / 'pattern_v5_native/Lord_R38_Tailored_Cape_Walk.blend'")
        text=text.replace('NATIVE_VERTICES, NATIVE_FACES, NATIVE_PHASES = 3256, 3132, 121','NATIVE_VERTICES, NATIVE_FACES, NATIVE_TRIANGLES, NATIVE_PHASES = 1413, 2629, 2629, 121')
        text=text.replace('NATIVE_PINS = [0, 1, 17, 18, 19, 20, 35, 36]','NATIVE_PINS = [5, 6, 23, 24, 25, 26, 42, 43]')
        start=text.index('CONNECTIVITY_HELPER =');end=text.index('\nCAPE =',start)
        text=text[:start]+"CONNECTIVITY_HELPER = OWN / 'fixed_triangle_connectivity.py'\nCONNECTIVITY_SHA256 = '"+sha(OWN/'fixed_triangle_connectivity.py')+"'\nACTOR_SHA256 = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'\nNATIVE_FREEZE = OWN.parent / 'PATTERN_NATIVE_FREEZE.json'\nNATIVE_FREEZE_SHA256 = '"+sha(OWN.parent/'PATTERN_NATIVE_FREEZE.json')+"'"+text[end:]
        text=text.replace("'compose_overview.py', 'DEPENDENCIES.json', 'pixel_guard.py')","'compose_overview.py', 'DEPENDENCIES.json', 'pixel_guard.py', 'fixed_triangle_connectivity.py')")
        start=text.index('def candidate_inputs(');end=text.index('\ndef verify_inputs(',start)
        text=text[:start]+'''def candidate_inputs(candidate):
    """Bind the actual triangular tailored garment and corrected source, never a grid assumption."""
    import numpy as np
    candidate=Path(candidate).resolve()
    require(candidate==CANDIDATE.resolve() and not candidate.is_symlink(),'Wrong selected tailored candidate')
    require(sha(NATIVE_FREEZE)==NATIVE_FREEZE_SHA256,'Selected native dispatch freeze changed')
    native_freeze=read_json(NATIVE_FREEZE)
    for path,digest in native_freeze['dependencies'].items():require(sha(path)==digest,'Native dependency drift: '+path)
    input_path=Path(native_freeze['input'])
    gate_path=Path(native_freeze['input_gate']);gate=read_json(gate_path)
    require(sha(input_path)==native_freeze['input_sha256'] and sha(gate_path)==native_freeze['input_gate_sha256'], 'Selected pattern/gate changed')
    require(gate['status']=='PASS' and gate['total_crossing_pairs']==0 and len(gate['targets'])==34
            and gate['source_sha256']==ACTOR_SHA256 and gate['input_sha256']==sha(input_path),'Input gate/source mismatch')
    build_path=candidate.parent/'build.json';build=read_json(build_path)
    require(Path(build['candidate']).resolve()==candidate and sha(candidate)==build['candidate_sha256'],'Saved candidate/build mismatch')
    actor=Path(build['source'])
    require(actor.resolve()==Path(native_freeze['source']).resolve() and build['source_sha256']==ACTOR_SHA256
            and sha(actor)==ACTOR_SHA256,'Corrected arm source changed')
    require(build['freeze_sha256']==NATIVE_FREEZE_SHA256 and build['input_sha256']==sha(input_path)
            and build['recipe_sha256']==sha(OWN.parent/'build_pattern_native.py'),'Native freeze/recipe/input mismatch')
    require(build['synthetic_closure'] is False,'Synthetic closing phase forbidden')
    setup_path=candidate.parent/'setup.json';setup=read_json(setup_path)
    require(setup['source_sha256']==ACTOR_SHA256 and setup['input_sha256']==sha(input_path)
            and setup['freeze_sha256']==NATIVE_FREEZE_SHA256 and setup['vertices']==NATIVE_VERTICES
            and setup['pins']==NATIVE_PINS and setup['warmup']==120 and setup['final_step']==600,'Wrong native pattern profile')
    actor_path=candidate.parent/'source_actor_phases.json';actor_receipt=read_json(actor_path)
    require(sha(actor_path)==build['actor_source_sha256'] and actor_receipt['source_sha256']==ACTOR_SHA256
            and actor_receipt['frames']==list(range(240,361)) and len(actor_receipt['hashes'])==121
            and actor_receipt['hashes'][0]==actor_receipt['hashes'][-1],'Missing original actor phase authority')
    raw_path=candidate.parent/'native_samples.npz'
    require(sha(raw_path)==build['native_samples_sha256'],'Actual raw sample hash differs')
    require(type(build['native_steps']) is int and 481<=build['native_steps']<=601,'Unexpected actual native sample count')
    start,end=build['selected']
    require(120<=start<end<build['native_steps'] and end-start==120 and (start-120)%120==0,'Wrong complete recorded cycle')
    require(sha(CONNECTIVITY_HELPER)==CONNECTIVITY_SHA256,'Generic actual connectivity checker changed')
    sys.path.insert(0,str(OWN));import fixed_triangle_connectivity as fc
    with np.load(raw_path,allow_pickle=False) as raw,np.load(input_path,allow_pickle=False) as fitted:
        positions,review=raw['positions'],raw['review_positions']
        require(positions.shape==(build['native_steps'],NATIVE_VERTICES,3)
                and review.shape==(121,NATIVE_VERTICES,3) and np.isfinite(positions).all()
                and np.array_equal(review,positions[start:end+1]),'Not actual finite selected native samples')
        require(np.array_equal(raw['frames'],np.arange(build['native_steps'])),'Raw clock differs')
        require(raw['faces'].shape==(NATIVE_FACES,3) and np.array_equal(raw['faces'],fitted['faces'])
                and raw['pins'].tolist()==NATIVE_PINS,'Tailored triangles/bindings differ')
        require(fitted['positions'].shape==(NATIVE_VERTICES,3) and fitted['uv'].shape==(NATIVE_FACES*3,2)
                and np.isfinite(fitted['uv']).all(),'Wrong fitted garment/UV dimensions')
        connection=fc.require_fixed_connectivity(raw['triangles'],raw['faces'],'Actual saved tailored fabric')
        byte_digest=connection['triangle_connectivity_sha256']
        require(byte_digest==build['exact_fixed_triangle_sha256']
                and raw['triangle_connectivity_sha256'].shape==(build['native_steps'],)
                and np.all(raw['triangle_connectivity_sha256']==byte_digest),'Actual native triangle proofs incomplete')
        clock=np.where(raw['frames']<=120,0,(raw['frames']-120)%120)
        require(np.array_equal(raw['binding_phase'],clock),'Actual binding clock differs')
        pin_error=float(np.linalg.norm(positions[:,NATIVE_PINS]-fitted['targets'][clock],axis=2).max())
        require(pin_error<.0001,'Actual native pins depart from original sewn targets')
        seam=float(np.linalg.norm(review[0]-review[-1],axis=1).max())
        require(abs(seam-build['loop_max_m'])<1e-9,'Actual open-loop gap differs from receipt')
    return {'source':str(candidate),'source_sha256':sha(candidate),'actor_source':str(actor),'actor_source_sha256':ACTOR_SHA256,
            'build_receipt':str(build_path),'build_sha256':sha(build_path),'native_samples':str(raw_path),'native_samples_sha256':sha(raw_path),
            'native_review_frames':[start,end],'native_steps':build['native_steps'],'native_wrap_gap_m':seam,'synthetic_closure':False,
            'native_setup_receipt':str(setup_path),'native_setup_sha256':sha(setup_path),'native_profile':setup,
            'native_actor_phase_receipt':str(actor_path),'native_actor_phase_sha256':sha(actor_path),
            'native_vertices':NATIVE_VERTICES,'native_faces':NATIVE_FACES,'native_phases':NATIVE_PHASES,
            'fixed_native_triangles_sha256':byte_digest,'fixed_oriented_connectivity_sha256':byte_digest,
            'fixed_native_triangle_count':connection['triangles'],'fixed_connectivity_checker_sha256':CONNECTIVITY_SHA256,
            'pattern_input':str(input_path),'pattern_input_sha256':sha(input_path),'input_gate':str(gate_path),'input_gate_sha256':sha(gate_path),
            'native_dispatch_freeze':str(NATIVE_FREEZE),'native_dispatch_freeze_sha256':NATIVE_FREEZE_SHA256,
            'native_all_sample_pin_error_m':pin_error}

''' +text[end:]
        text=text.replace("require(sha(inputs['native_actor_phase_receipt']) == inputs['native_actor_phase_sha256'], 'Frozen original actor phase authority changed')", "require(sha(inputs['native_actor_phase_receipt']) == inputs['native_actor_phase_sha256'], 'Frozen original actor phase authority changed')\n    for key in ('pattern_input','input_gate','native_dispatch_freeze'):\n        if key in inputs:require(sha(inputs[key])==inputs[key+'_sha256'],'Selected patterned input drift: '+key)")
        text=text.replace("require(record['native_profile']['physical_grid'] == [88, 37]", "require(record['native_profile']['vertices'] == NATIVE_VERTICES")
        text=text.replace('NATIVE_FACES * 2','NATIVE_TRIANGLES')
    elif name=='render.py':
        text=text.replace("still_frame = (282 if view == 'rear_quarter' else 330)","still_frame = (300 if view == 'rear_quarter' else 240)")
        # Validate exact UVs and actual original actor before any image.
        anchor="    def check_connectivity(label):"
        extra='''    with np.load(inputs['pattern_input'],allow_pickle=False) as fitted:
        uv=np.empty(len(cape.data.uv_layers.active.data)*2,np.float32)
        cape.data.uv_layers.active.data.foreach_get('uv',uv)
        require(uv.shape==(len(fitted['uv'])*2,) and float(np.max(np.abs(uv.reshape(-1,2)-fitted['uv'])))<1e-7,'Saved fitted UV coordinates changed')
    sys.path.insert(0,str(REPO/'art/tools'));import gear_kit as actor_gear
    actor=read_json(inputs['native_actor_phase_receipt'])
    import hashlib
    rigs=sorted(ob.name for ob in bpy.data.objects if ob.type=='ARMATURE')
    for index in range(121):
        bpy.context.scene.frame_set(240+index);bpy.context.view_layer.update();h=hashlib.sha256()
        for name in actor['visible']:
            v,t=actor_gear.world_mesh(bpy.data.objects[name]);h.update(name.encode());h.update(v.tobytes());h.update(t.tobytes())
        for name in rigs:
            rig=bpy.data.objects[name];h.update(name.encode());h.update(np.asarray(rig.matrix_world).tobytes())
            for bone in rig.pose.bones:h.update(bone.name.encode());h.update(np.asarray(bone.matrix).tobytes())
        require(h.hexdigest()==actor['hashes'][index],'Original corrected actor differs in saved replay phase '+str(index))
'''
        assert anchor in text;text=text.replace(anchor,extra+'\n'+anchor)
        text=text.replace("'scope': 'Exact saved native keys/action", "'source_actor_integer_phases_checked':121,\n                  'fitted_UV_coordinates_checked':True,\n                  'scope': 'Exact saved native keys/action")
    elif name=='package_video.py':
        text=text.replace("'quads': sources['quarter'][1]['native_faces']","'faces': sources['quarter'][1]['native_faces']")
    path=OWN/name;assert not path.exists(),name;path.write_text(text);ast.parse(text)
    mapping[name]={'source':str(source.relative_to(REPO)),'source_sha256':sha(source),'prepared_sha256':sha(path)}
deps=json.loads((OLD/'DEPENDENCIES.json').read_text())
deps['repo_files']={path:digest for path,digest in deps['repo_files'].items() if 'uniform_input_v1' not in path}
deps['repo_files'][(OWN/'fixed_triangle_connectivity.py').relative_to(REPO).as_posix()]=sha(OWN/'fixed_triangle_connectivity.py')
with (OWN/'DEPENDENCIES.json').open('x') as f:json.dump(deps,f,indent=2);f.write('\n')
with (OWN/'PORT_PROVENANCE.json').open('x') as f:json.dump(mapping,f,indent=2);f.write('\n')
print('Prepared eight production modules and generic checker; no native save or render')
