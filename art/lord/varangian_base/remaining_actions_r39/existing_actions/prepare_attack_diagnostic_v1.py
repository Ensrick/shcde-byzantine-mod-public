"""Create a new guarded native attack diagnostic; do not launch Blender.

The frozen overhead writer is an interface source, never modified. This fresh
writer records exact attachment witnesses and may save a clearly unaccepted
preview actor only for typed source attachment contacts. All critical criteria,
including the original native/guide matrix check, remain production refusals.
"""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
PEER = OWN.parent / 'mapping_review'
REPO = OWN.parents[4]
WORK = Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


parent = PEER / 'build_overhead_v8.py'
parent_freeze = json.loads((PEER / 'OVERHEAD_V8_FREEZE.json').read_text())
for path, expected in parent_freeze['sha256'].items():
    assert sha(path) == expected, ('Frozen parent dependency drift', path)
text = parent.read_text()


def replace(old, new):
    global text
    assert text.count(old) == 1, ('Ambiguous derivation', old)
    text = text.replace(old, new)


replace("OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'",
        "OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/existing_actions'\nPEER=OWN.parent/'mapping_review'")
replace("PLAN=WORK/'mapping_review/reachable_overhead_v7/PLAN.json'\nSLIDE=PLAN.with_name('AXIAL_SLIDE_CONTRACT.json')\nMETA=WORK/'existing_actions/samples_v2/overhead.json'",
        "ACTION=sys.argv[sys.argv.index('--')+1];require_action=('sweep','right_diagonal');assert ACTION in require_action\nLABEL={'sweep':'Sweep','right_diagonal':'Right_Diagonal'}[ACTION]\nPLAN=WORK/('existing_actions/reachable_'+ACTION+('_grip_v1' if ACTION=='sweep' else '_grip_v2')+'/PLAN.json')\nSLIDE=PLAN.with_name('AXIAL_SLIDE_CONTRACT.json')\nMETA=WORK/('existing_actions/samples_v2/'+ACTION+'.json')")
replace("str(OWN.parent/'existing_actions'),str(OWN)]", "str(OWN),str(PEER)]")
replace("    out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)",
        "    out=Path(sys.argv[sys.argv.index('--')+2]);out.mkdir(parents=True,exist_ok=False)")
replace("freeze=load(OWN/'OVERHEAD_V8_FREEZE.json')", "freeze=load(OWN/'ATTACK_DIAGNOSTIC_V1_FREEZE.json')")
replace("source_samples=np.load(meta['samples_file']);require(len(plan['rows'])==len(source_samples['phases'])==181,'Incomplete action')",
        "source_samples=np.load(meta['samples_file']);N=len(source_samples['phases']);END=240+N-1;require(N==meta['sample_count']==len(plan['rows']) and N in (177,181),'Incomplete action')")
replace("rigid['samples']==181", "rigid['samples']==N")
replace("body_action.name='Lord_R39_Current_Overhead_Approved_Body_60Hz'",
        "body_action.name='Lord_R39_UNACCEPTED_'+LABEL+'_Approved_Body_60Hz'")
replace('scene.frame_start=240;scene.frame_end=420;', 'scene.frame_start=240;scene.frame_end=END;')
text = text.replace('range(181)', 'range(N)').replace("samples=181,rows=rows", "samples=N,rows=rows")
text = text.replace("len(curve.keyframe_points)==181", "len(curve.keyframe_points)==N")
text = text.replace("'Lord_R39_Current_Overhead_Neutral_Wrist_Arms_60Hz'", "'Lord_R39_UNACCEPTED_'+LABEL+'_Neutral_Wrist_Arms_60Hz'")
text = text.replace("'Lord_R39_Overhead_Source_Axial_Slide_60Hz'", "'Lord_R39_UNACCEPTED_'+LABEL+'_Source_Axial_Slide_60Hz'")
text = text.replace("out/'Lord_R39_Current_Overhead_Actor.blend'", "out/('Lord_R39_UNACCEPTED_'+LABEL+'_Diagnostic_Actor.blend')")
text = text.replace('range=[240,420]', 'range=[240,END]')

# Native physical evaluation has exactly one temporary evaluated mesh per object
# per phase. Real evaluated triangle/polygon/material identities travel with it.
replace("def render_surface(ob):\n    v,t=gk.world_mesh(ob)\n    require(len(v)>0 and len(t)>0,'Empty actual physical selection '+ob.name)\n    return v,t,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)",
'''SURFACE_METADATA={}
def render_surface(ob):
    dg=bpy.context.evaluated_depsgraph_get();evaluated=ob.evaluated_get(dg);mesh=evaluated.to_mesh()
    try:
        co=np.empty(len(mesh.vertices)*3);mesh.vertices.foreach_get('co',co);world=matrix(evaluated.matrix_world)
        v=co.reshape(-1,3)@world[:3,:3].T+world[:3,3];mesh.calc_loop_triangles()
        tri=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32);mesh.loop_triangles.foreach_get('vertices',tri);t=tri.reshape(-1,3)
        polygons=np.array([f.polygon_index for f in mesh.loop_triangles],dtype=np.int32)
        materials=np.array([mesh.polygons[p].material_index for p in polygons],dtype=np.int32)
        SURFACE_METADATA[ob.name]=dict(polygons=polygons,materials=materials,slots=[s.material.name if s.material else None for s in ob.material_slots])
    finally:evaluated.to_mesh_clear()
    require(len(v)>0 and len(t)>0,'Empty actual physical selection '+ob.name)
    return v,t,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
''')
replace("    original_mace_binding=(mace.parent.name,mace.parent_type,mace.parent_bone,matrix(mace.matrix_parent_inverse))",
'''    original_mace_binding=(mace.parent.name,mace.parent_type,mace.parent_bone,matrix(mace.matrix_parent_inverse))
    dg0=bpy.context.evaluated_depsgraph_get();dg0.update();er0=rig.evaluated_get(dg0);em0=mace.evaluated_get(dg0)
    native_hand0=matrix(er0.matrix_world@er0.pose.bones['hand_r'].matrix);native_mace0=matrix(em0.matrix_world)
    native_binding0=np.linalg.inv(native_hand0)@native_mace0@np.linalg.inv(original_mace_basis)
    ad=mace.animation_data
    (out/'ORIGINAL_NATIVE_MACE_STACK.json').write_text(json.dumps(dict(parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,
       parent_inverse=matrix(mace.matrix_parent_inverse).tolist(),basis=original_mace_basis.tolist(),native_hand_world=native_hand0.tolist(),native_mace_world=native_mace0.tolist(),
       independently_derived_native_binding=native_binding0.tolist(),rotation_mode=mace.rotation_mode,rotation_euler=list(mace.rotation_euler),rotation_quaternion=list(mace.rotation_quaternion),scale=list(mace.scale),
       constraints=[dict(name=c.name,type=c.type,mute=c.mute,influence=c.influence) for c in mace.constraints],
       action=ad.action.name if ad and ad.action else None,nla=[] if not ad else [dict(name=t.name,mute=t.mute) for t in ad.nla_tracks],
       drivers=[] if not ad else [dict(path=d.data_path,index=d.array_index,mute=d.mute,expression=d.driver.expression,type=d.driver.type) for d in ad.drivers]),indent=2)+'\\n',encoding='utf-8')''')
replace("    require(all(n in torso_names for n in ('CC0_Head_Only','Lord_Helmet_Circle','Lord_R14_Lamellar_Torso','Male_Peasant_Legs')),'Incomplete actual arm/body/head target selection')",
'''    require(all(n in torso_names for n in ('CC0_Head_Only','Lord_Helmet_Circle','Lord_R14_Lamellar_Torso','Male_Peasant_Legs')),'Incomplete actual arm/body/head target selection')
    from contact_witness_geometry import pair_witnesses
    eligible_arms={n for n in arm_names if n.startswith(('Lord_R30_Scale_','Lord_R30_Proximal_Shoulder_Underlay_'))}
    eligible_body={'Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard'}
    baseline_surfaces={n:render_surface(bpy.data.objects[n]) for n in eligible_arms|eligible_body}
    source_attachment_pairs={a+'/'+b:[list(p) for p in baseline_surfaces[a][2].overlap(baseline_surfaces[b][2])]
                             for a in sorted(eligible_arms) for b in sorted(eligible_body)}
    source_attachment_pairs={name:pairs for name,pairs in source_attachment_pairs.items() if pairs}
    (out/'ORIGINAL_ATTACHMENT_PAIRS.json').write_text(json.dumps(dict(status='ORIGINAL SOURCE CONTACT PAIRS; NOT A CLEARANCE WAIVER',source_sha256=SOURCE_SHA,frame=240,pairs=source_attachment_pairs),indent=2)+'\\n',encoding='utf-8')
    del baseline_surfaces
    def critical(records):return [row for row in records if row['kind']!='unclassified_source_attachment_contact']
    def attachment_witness(arm,target,pairs,surfaces):
        av,at,_=surfaces[arm];bv,bt,_=surfaces[target];a_meta=SURFACE_METADATA[arm];b_meta=SURFACE_METADATA[target]
        side=arm[-1];joints={n:np.linalg.inv(matrix(rig.matrix_world@rig.pose.bones[n+'_'+side].matrix)) for n in ('clavicle','upperarm','lowerarm')}
        witnesses=[]
        for ai,bi in pairs:
            af=av[at[ai]];bf=bv[bt[bi]]
            try:details=pair_witnesses(af,bf)
            except ValueError as error:details=dict(status='DEGENERATE OR INDETERMINATE ACTUAL PAIR; UNCLASSIFIED',error=str(error))
            witnesses.append(dict(arm_triangle=int(ai),body_triangle=int(bi),arm_polygon=int(a_meta['polygons'][ai]),body_polygon=int(b_meta['polygons'][bi]),
                   arm_material_index=int(a_meta['materials'][ai]),body_material_index=int(b_meta['materials'][bi]),
                   arm_material=a_meta['slots'][a_meta['materials'][ai]] if a_meta['materials'][ai]<len(a_meta['slots']) else None,
                   body_material=b_meta['slots'][b_meta['materials'][bi]] if b_meta['materials'][bi]<len(b_meta['slots']) else None,
                   arm_actual_face_world=af.tolist(),body_actual_face_world=bf.tolist(),
                   actual_joint_local={name:dict(arm_face=point(transform,af).tolist(),body_face=point(transform,bf).tolist()) for name,transform in joints.items()},
                   geometric_witness=details))
        return dict(arm=arm,body=target,current_pairs=[list(p) for p in pairs],source_entry_pairs=source_attachment_pairs.get(arm+'/'+target,[]),
                    classification='UNCLASSIFIED source attachment; diagnostic-only, production refused',witnesses=witnesses,
                    depth_scope='Finite edge/triangle endpoints and signed local face-plane offsets only; not closed-volume penetration depth or visible seam approval.')''')

replace("        W=matrix(em.matrix_world);require(np.max(abs(W-row['weapon_world']))<4e-6,'Actual mace transform differs from location-only plan')",
'''        W=matrix(em.matrix_world);guide_matrix_error=float(np.max(abs(W-row['weapon_world'])))
        native_hand=matrix(er.matrix_world@er.pose.bones['hand_r'].matrix)
        independently_expected=native_hand@native_binding0@matrix(mace.matrix_basis)
        affine_error=float(np.max(abs(W-independently_expected)))
        native_record=dict(frame=frame,source_phase=row['source_phase'],actual_mace_world=W.tolist(),guide_mace_world=row['weapon_world'],
             actual_right_hand_world=native_hand.tolist(),actual_mace_basis=matrix(mace.matrix_basis).tolist(),independently_expected_native_mace=independently_expected.tolist(),
             native_parent_affine_matrix_error=affine_error,guide_native_mace_matrix_error=guide_matrix_error,original_guide_limit=4e-6,guide_gate_pass=guide_matrix_error<4e-6)
        with (out/'NATIVE_MACE_MATRICES.jsonl').open('a',encoding='utf-8') as observer:observer.write(json.dumps(native_record)+'\\n')
        require(guide_matrix_error<4e-6,'Actual mace transform differs from location-only plan; actual failed matrices retained')''')
replace("        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty};wv,wt,weapon=surfaces['Lord_Mace']",
        "        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty};wv,wt,weapon=surfaces['Lord_Mace']\n        require(float(wv[:,2].min())>=-.002,'Actual physical weapon crosses floor')")
replace("        arm_contacts={}", "        arm_contacts={};attachment_records=[]")
replace("                if pairs:bad.append(dict(kind='unclassified_arm_body_contact',object=arm+'/'+target,pairs=[list(q) for q in pairs]))",
'''                if pairs:
                    name=arm+'/'+target
                    if name in source_attachment_pairs:
                        bad.append(dict(kind='unclassified_source_attachment_contact',object=name,pairs=[list(q) for q in pairs]))
                        attachment_records.append(attachment_witness(arm,target,pairs,surfaces))
                    else:bad.append(dict(kind='critical_unclassified_arm_body_contact',object=name,pairs=[list(q) for q in pairs]))''')
replace("                 actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,violations=bad)",
'''                 guide_native_mace_matrix_error=guide_matrix_error,native_parent_affine_matrix_error=affine_error,
                 actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,unclassified_source_attachment_witnesses=attachment_records,violations=bad)''')
replace("        rows.append(rec)\n        violations.extend(dict(frame=frame,**v) for v in bad)",
'''        rows.append(rec)
        with (out/'PHASE_OBSERVATIONS.jsonl').open('a',encoding='utf-8') as checkpoint:checkpoint.write(json.dumps(rec)+'\\n')
        (out/'CHECKPOINT.json').write_text(json.dumps(dict(status='UNACCEPTED native observations',phase_count=len(rows),last_frame=frame,expected=N,keyed_readback=not set_unkeyed_pose))+'\\n',encoding='utf-8')
        violations.extend(dict(frame=frame,**v) for v in bad)''')
replace("        require(not violations,'Actual surface contacts require classification/correction before arm keys or candidate save')",
'''        require(not critical(violations),'Critical actual native surfaces block all keys/save')
        preview_only=bool(violations)
        (out/'PRODUCTION_REFUSAL.json').write_text(json.dumps(dict(status='STRICT PRODUCTION REFUSED: unclassified source attachments' if preview_only else 'STRICT critical/native samples pass; independent saved/pixels still pending',
             diagnostic_preview_only=True,unclassified_attachment_count=len(violations),critical_count=len(critical(violations)),
             source_attachment_scope=sorted(source_attachment_pairs),authorization='Root authorized an UNACCEPTED PREVIEW-ONLY diagnostic actor for these source attachment observations only; no cape/promotion/install until resolved and reviewed.'),indent=2)+'\\n',encoding='utf-8')''')
replace("        require(not violations,'Keyed native readback has unclassified actual contacts')",
'''        require(not critical(violations),'Keyed native readback has critical actual contacts')
        terminal_surfaces={n:gk.world_mesh(bpy.data.objects[n]) for n in nonempty};holds=[]
        for held_frame in (END+1,END+30,END+120):
            scene.frame_set(held_frame);bpy.context.view_layer.update();source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
            held_errors={}
            for name,(verts,tris) in terminal_surfaces.items():
                actual,topology=gk.world_mesh(bpy.data.objects[name]);require(np.array_equal(topology,tris),'Terminal actual topology changed '+name)
                held_errors[name]=float(np.max(abs(actual-verts)))
            require(max(held_errors.values())<2e-6,'Inclusive final actor hold failed')
            holds.append(dict(frame=held_frame,maximum_actual_visible_mesh_component_m=max(held_errors.values())))
        (out/'TERMINAL_HOLDS.json').write_text(json.dumps(dict(status='PASS actual visible actor holds',rows=holds),indent=2)+'\\n',encoding='utf-8')''')
replace("result=dict(status='BUILT SAMPLED NATIVE ACTOR ONLY; saved reopening, cloth, eight-view pixels and author review pending',source_sha256=SOURCE_SHA,",
'''result=dict(status='UNACCEPTED PREVIEW-ONLY NATIVE DIAGNOSTIC; production refused pending source attachment/visual review',diagnostic_preview_only=True,production_accepted=False,source_sha256=SOURCE_SHA,''')
replace("                    limitations='No cloth simulation, independent saved-file audit, continuous/coplanar/closed-volume certificate, eight-view pixels, author acceptance, native slot timing, sprite export or game installation.')",
'''                    unclassified_source_attachment_count=len(violations),actual_terminal_holds=holds,
                    limitations='UNACCEPTED preview only. All critical guards checked, but specifically typed source arm-armor attachments remain unclassified; exact native face/material/joint-local/face-plane witnesses retained, no count waiver or production acceptance. No cloth simulation, independent saved audit, continuous/coplanar/closed-volume certificate,8-view pixels, author acceptance, native timing, export or installation.')''')
replace("               completed_native_phases=len(rows),rows=rows,violations=violations,source_sha256=sha(SOURCE),arm_keys_written=bool(rig.animation_data and rig.animation_data.action),native_saved=False),indent=2)+'\\n',encoding='utf-8')",
'''               completed_native_phases=len(rows),rows=rows,violations=violations,source_sha256=sha(SOURCE),arm_keys_written=bool(rig.animation_data and rig.animation_data.action),native_saved=False),indent=2)+'\\n',encoding='utf-8')''')
text = text.replace('OVERHEAD_NATIVE_PREKEY', 'ATTACK_NATIVE_PREKEY').replace('COMPLETE_OVERHEAD_ACTOR', 'COMPLETE_UNACCEPTED_ATTACK_ACTOR')
ast.parse(text)
writer = OWN / 'build_attack_diagnostic_v1.py'
assert not writer.exists()
writer.write_text(text, encoding='utf-8')
receipt = OWN / 'ATTACK_DIAGNOSTIC_V1_DERIVATION.json'
assert not receipt.exists()
receipt.write_text(json.dumps(dict(status='PREPARED writer only; no native launch/freeze yet',
     parent_recipe=str(parent), parent_recipe_sha256=sha(parent), parent_freeze_sha256=sha(PEER/'OVERHEAD_V8_FREEZE.json'),
     recipe_sha256=sha(writer), generator_sha256=sha(__file__),
     changes='Sweep177/diagonal181 complete source-body copy on native60Hz with unchanged approved R26/R28 control limits/fists/wrists/mace mount and source axial location. Retain actual parent-affine diagnostics before unchanged strict4e-6 guide gate. Only observed original source scale/proximal-underlay contacts with torso/cushion/collar can create explicitly UNACCEPTED diagnostic actor, with full actual face/material/joint-local and signed plane-offset witnesses. Other contact/bounds/grasp/numeric gates remain hard refusals; production/cape/install not authorized. Per-phase checkpoints plus inclusive final holds added.',
     limitations='Unlaunched source-derived recipe. Independent code review and frozen dependency/dispatch contract required before root grants any native run.'), indent=2)+'\n', encoding='utf-8')
print(writer, sha(writer), flush=True)
