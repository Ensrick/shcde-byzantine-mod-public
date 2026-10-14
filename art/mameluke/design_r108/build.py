from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *

KINDS={'scale':[('saber','relaxed'),('saber','attentive'),('saber','look'),('lance','relaxed'),('lance','attentive')],
       'lamellar':[('lance','relaxed'),('lance','attentive')]}
sources={k:cached(k) for k in CAP}
records=json.loads((H/'banks_receipt.json').read_text()) if (H/'banks_receipt.json').exists() else {}
selected=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(KINDS)
assert selected and all(s in KINDS for s in selected)
for style in selected:
    assert style not in records,'Preserve a verified saved bank; explicitly select only unfinished styles'
    cases=KINDS[style]
    src=opened(style);r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE]
    before=a.snapshot();bindings=binding_state();fingers={n:np.array(r.pose.bones[n].matrix_basis) for n in FINGERS(r)};assert len(fingers)==40
    lengths={b.name:b.length for b in r.pose.bones};profile=json.loads(r['cataphract_arm_guard_setup']);scope=cuff_scope(style)
    for ac in bpy.data.actions:ac.use_fake_user=True
    # This is the exact previously approved sleeve correction, not a resculpt.
    lance=bpy.data.objects[LANCE];raw=np.array([v.co[:] for v in lance.data.vertices]);target=sources['lance_relaxed']['lance_raw'];assert raw.shape==target.shape
    changed=np.flatnonzero(np.any(raw!=target,axis=1));allowed={i for p in lance.data.polygons if p.material_index==3 for i in p.vertices}
    assert len(allowed)==32 and set(changed)<=allowed,('Unexpected lance mesh mismatch',len(changed))
    if len(changed):lance.data.vertices.foreach_set('co',target.astype(np.float32).reshape(-1));lance.data.update()
    corrected_lance_hash=a.g.geo(lance)
    presets={};expected={};checks={}
    for loadout,kind in cases:
        ident=style+'_'+loadout+'_'+kind;d=sources[kind];cap=CAP[kind]
        for n,rest in cap['rest'].items():assert a.g.rest(r).get(n)==rest,('Current native rig differs',n)
        old=sources['lance_'+kind] if loadout=='lance' else None
        # Every right control and descendant used by the carry has identical rest.
        if old is not None:
            for n in [*CTRL,'upperarm_r','lowerarm_r','hand_r']:
                assert CAP['lance_'+kind]['rest'][n]==a.g.rest(r)[n],('Old lance right rest differs',n)
        requested=[cap['actions'][n] for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD]]
        same_file=cap['source_sha256']==src['scene_sha256']
        if same_file:
            imported=[bpy.data.actions[name].copy() for name in requested]
            write('self_append_guard.json',{'original_failed_path':'BKE_blendfile_link during same-native libraries.load in build_3; native crash evidence retained.','source_sha256':cap['source_sha256'],'appearance_sha256':src['scene_sha256'],'old_would_self_append':'RED','new_operation':'Copy actual existing complete Action datablocks; never self-link the current file.','new_same_file_link_attempts':0,'copied_actions':requested,'status':'GREEN copy branch reached; complete native verification remains required.'})
        else:
            with bpy.data.libraries.load(cap['source'],link=False) as (library,dest):dest.actions=requested
            imported=list(dest.actions)
        acts={}
        for n,act in zip([a.ACTOR,a.HORSE,a.SWORD,a.SHIELD],imported):
            assert act is not None;act.name='R108_'+ident+'_'+n;act.use_fake_user=True;acts[n]=act.name
        def curve_signature(action,omit_controls=False):
            omit={r.pose.bones[n].path_from_id('rotation_euler') for n in CTRL} if omit_controls else set()
            return a.g.digest([(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points]) for fc in action.fcurves if fc.data_path not in omit])
        source_body_signature=curve_signature(bpy.data.actions[acts[a.ACTOR]],loadout=='lance')
        if loadout=='lance':
            action=bpy.data.actions[acts[a.ACTOR]]
            for n in CTRL:
                j=list(old['names']).index(n);basis=old['basis'][:,j]
                assert np.max(np.abs(basis-basis[0]))<2e-5,('Source carry control unexpectedly moves',n)
                euler=Matrix(basis[0]).to_euler(r.pose.bones[n].rotation_mode)
                path=r.pose.bones[n].path_from_id('rotation_euler')
                curves={fc.array_index:fc for fc in action.fcurves if fc.data_path==path};assert set(curves)=={0,1,2}
                for axis,fc in curves.items():
                    for key in fc.keyframe_points:
                        key.co.y=float(euler[axis]);key.handle_left.y=float(euler[axis]);key.handle_right.y=float(euler[axis])
                    fc.update()
            assert curve_signature(action,True)==source_body_signature,'Changed source motion outside four carry controls'
            acts[a.SWORD]=None
        acts[LANCE]=None
        mounts=CAP['lance_'+kind]['mounts'] if loadout=='lance' else CAP['lance_relaxed']['mounts']
        p={'id':ident,'style':style,'loadout':loadout,'idle':kind,'end':cap['end'],'fps':40,'duration_seconds':(cap['end']-1)/40,'actions':acts,'mounts':mounts,'source':cap['source'],'source_sha256':cap['source_sha256'],'lance_carry_source':CAP['lance_'+kind] if loadout=='lance' else None}
        activate(p);rows=[];previous={};basis_rows=[];world_rows=[];posed_rows=[];contact_rows=[]
        indices=np.arange(0,len(d['phases']),int((len(d['phases'])-1)/72))
        assert len(indices)==73
        for sample,i in enumerate(indices):
            phase=d['phases'][i]
            a.frame(float(phase))
            a.controls.validate(r,profile)
            exclude=set(CTRL) if loadout=='lance' else set()
            errors={'body_basis':max(a.err(r.pose.bones[n].matrix_basis,d['basis'][i,j]) for j,n in enumerate(d['names']) if n not in exclude),
                    'actor_world':a.err(r.matrix_world,d['actor_world'][i]),'horse_world':a.err(h.matrix_world,d['horse_world'][i]),
                    'horse_basis':a.err([b.matrix_basis for b in h.pose.bones],d['horse_basis'][i]),'horse_surface':a.err(a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']),d['horse_surface'][i]),
                    'shield':a.err(bpy.data.objects[a.SHIELD].matrix_world,d['shield_world'][i]),'fingers':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in fingers.items()),
                    'scales':max(a.err(r.pose.bones[n].scale,Matrix(d['basis'][i,j]).decompose()[2]) for j,n in enumerate(d['names'])),
                    'locations':max(a.err(r.pose.bones[n].location,Matrix(d['basis'][i,j]).translation) for j,n in enumerate(d['names']))}
            errors['native_lance_mount']=a.err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects[LANCE].matrix_world,p['mounts'][LANCE])
            if loadout=='lance':errors['native_saber_stow_mount']=a.err((r.matrix_world@r.pose.bones['pelvis'].matrix).inverted()@bpy.data.objects[a.SWORD].matrix_world,p['mounts'][a.SWORD])
            assert max(errors.values())<2e-5,(ident,phase,errors)
            rows.append(errors)
            basis_rows.append(np.array([b.matrix_basis for b in r.pose.bones]));posed_rows.append(np.array([b.matrix for b in r.pose.bones]));world_rows.append(np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]))
            if i%int((len(d['phases'])-1)/36)==0:
                hits=cuff_contacts(scope);contact_rows.append({'frame':float(phase),'cuff':hits})
                metal='Mameluke_R88_Cataphract_R83_Full_Original_boots' if style=='scale' else 'Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
                assert hits[metal]['exposed_hand_crossings']==0,('Metal cuff/original exposed hand contact',ident,phase,hits)
                if i%int((len(d['phases'])-1)/18)==0:
                    equipped=weapon_contacts(loadout);contact_rows[-1]['weapon']=equipped
                    assert not equipped['unintended_crossings'] and equipped['weapon_floor_m']>-.002,('Equipped contact',ident,phase,equipped)
            if sample%24==0:print('## adopt current complete idle',ident,float(phase),flush=True)
        seam=max(a.err(basis_rows[0],basis_rows[-1]),a.err(posed_rows[0],posed_rows[-1]),a.err(world_rows[0],world_rows[-1]));assert seam<2e-5
        expected[ident]={'basis':np.array(basis_rows),'posed':np.array(posed_rows),'world':np.array(world_rows)}
        presets[ident]=p;checks[ident]={'samples':len(rows),'original_complete_body_fcurve_signature':source_body_signature,'maximum_errors':{k:max(x[k] for x in rows) for k in rows[0]},'loop_seam_error':seam,'cuff_observations':contact_rows}
    # Compare originals, allowing only the accepted hidden pole sleeve migration.
    before['meshes'][LANCE]=corrected_lance_hash;protected=a.verify_protected(before)
    first=list(presets)[0];activate(presets[first]);bpy.context.scene.render.fps=40;bpy.context.scene.render.fps_base=1
    bpy.context.scene['Mameluke_R108_presets']=json.dumps(presets)
    bpy.context.scene['Mameluke_R108_author_review']='pending'
    path=O/('Mameluke_R108_'+style.title()+'_Idle_Bank.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=a.g.sha(path)
    bpy.ops.wm.open_mainfile(filepath=str(path));r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE];a.verify_protected(before)
    for ident,p in presets.items():
        activate(p);d=sources[p['idle']];ex=expected[ident];maxima={'basis':0,'posed':0,'world':0};recontacts=[]
        indices=np.arange(0,len(d['phases']),int((len(d['phases'])-1)/72))
        for sample,i in enumerate(indices):
            phase=d['phases'][i]
            a.frame(float(phase));a.controls.validate(r,profile)
            for k,v in [('basis',[b.matrix_basis for b in r.pose.bones]),('posed',[b.matrix for b in r.pose.bones]),('world',[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])]:maxima[k]=max(maxima[k],a.err(v,ex[k][sample]))
            if i%int((len(d['phases'])-1)/36)==0:
                recontacts.append({'frame':float(phase),'cuff':cuff_contacts(scope)})
                if i%int((len(d['phases'])-1)/18)==0:recontacts[-1]['weapon']=weapon_contacts(p['loadout'])
        assert max(maxima.values())<2e-5,(ident,maxima)
        assert recontacts==checks[ident]['cuff_observations'],('Saved cuff observations differ',ident)
        checks[ident]['saved_reopened_maximum_errors']=maxima
        print('## saved full idle bank verified',ident,maxima,flush=True)
    after=binding_state();allowed={LANCE,a.SWORD};assert {k:v for k,v in after.items() if k not in allowed}=={k:v for k,v in bindings.items() if k not in allowed}
    records[style]={'scene':str(path),'scene_sha256':digest,'appearance_source':src,'presets':presets,'checks':checks,'protected':protected,'original_fingers':len(fingers),'lance_sleeve_changed_vertices':changed.tolist(),'preserved_bindings_except_loadout_saber_lance':len(bindings)-2,'author_review':'pending','installed':False,'limits':'73 full pose/source/hand/horse/gear observations and complete source body curve identity;37 fixed changed-cuff face observations against complete glove and fixed1692-triangle original right hand,19 whole equipped weapon observations per action, repeated after save. Covered forearm/lining overlaps are recorded OPEN; exposed-hand metal must clear. Sampled checks are not all-body or continuous clearance. Existing underarm concerns, five final horse coats, palette gallery and sprites/game remain open.'}
    write('banks_receipt.json',records)
