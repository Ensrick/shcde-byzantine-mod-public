"""Use independent native R12 banners at matching phases on the R11 cape clock."""
def attach_livelier_banners(rep,body,cache_dir):
    import bpy,json,hashlib,shutil,math
    from pathlib import Path
    from clock import map_frame,source_phases
    import numpy as np
    src=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r14/icon_bearer_varangian_cut_response_r14_LOCAL.blend')
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(src)=='c088a3539d9a782423a671b3c9481ec3b276d813ee375a4dfbc36c705a324bfd'
    src_rep=json.loads((src.parent/'receipt.json').read_text());src_body=json.loads((src.parent/'body_receipt.json').read_text())
    records=src_rep['native_cloths'][1:]
    names=[r['object'] for r in records]+[f'IB_Cut_Response_R12_Pendant_{i}' for i in range(1,6)]+['IB_Cut_Response_R12_Conforming_Eagle_Print']
    originals=set(bpy.data.objects);original_meshes=set(bpy.data.meshes);original_armatures=set(bpy.data.armatures);original_materials={m.name:m for m in bpy.data.materials};original_images={i.name:i for i in bpy.data.images}
    with bpy.data.libraries.load(str(src),link=False) as (data,loaded):
        assert all(n in data.objects for n in names);loaded.objects=list(names)
    imported=dict(zip(names,loaded.objects))
    assert len(imported)==len(names) and all(o is not None for o in imported.values())
    dependency_names={o:o.name for o in set(bpy.data.objects)-originals-set(imported.values())}
    allowed_dependencies={'IB_Banner','IB_Icon_Standard','IB_R64_Standard_Palm_Socket','Shared_Humanoid_CC0_Rig','Shared_Humanoid_Height'}
    base_name=lambda name:name.rsplit('.',1)[0] if name.rsplit('.',1)[-1].isdigit() else name
    assert all(base_name(n) in allowed_dependencies for n in dependency_names.values()),dependency_names
    def inverse(f):
        knots=src_body['retiming']['knots']
        for a,b in zip(knots,knots[1:]):
            if f<=b[1]:return a[0]+(f-a[1])*(b[0]-a[0])/(b[1]-a[1])
        a,b=knots[-2:];return b[0]+(f-b[1])*(b[0]-a[0])/(b[1]-a[1])
    mapped=lambda f:map_frame(inverse(f),body['retiming'])
    # Original material slots are identical in R11/R12/R14. Coalesce imported
    # duplicates back to those actual IDs; never edit the original node trees.
    for requested,o in imported.items():
        suffix=('Banner_Main' if requested==names[0] else 'Banner_Left' if requested==names[1] else 'Banner_Right' if requested==names[2] else requested.removeprefix('IB_Cut_Response_R12_'))
        o.name='IB_Cut_Response_R15_'+suffix
        expected_parent='IB_Icon_Standard' if 'Pendant_' in requested else 'IB_Banner' if 'Conforming_Eagle_Print' in requested else None
        assert not o.constraints and o.parent_type=='OBJECT',(o.name,'Unexpected constraint or bone parenting')
        if expected_parent:
            assert o.parent and base_name(o.parent.name)==expected_parent,(o.name,'Unverified parent')
            inverse_matrix=o.matrix_parent_inverse.copy()
            o.parent=bpy.data.objects[expected_parent]
            o.matrix_parent_inverse=inverse_matrix
        else:assert o.parent is None,(o.name,'Unexpected frozen-banner parent')
        assert not any(m.type in ('ARMATURE','CLOTH') for m in o.modifiers),(o.name,'Frozen display required')
        bpy.context.scene.collection.objects.link(o)
        for i,m in enumerate(o.data.materials):
            if m is None:continue
            base=m.name.rsplit('.',1)[0] if m.name.rsplit('.',1)[-1].isdigit() else m.name
            assert base in original_materials,base
            o.data.materials[i]=original_materials[base]
        owner=o.data.shape_keys if o.data.shape_keys else o
        assert owner.animation_data and owner.animation_data.action,o.name
        act=owner.animation_data.action.copy();act.name='IB_Cut_Response_R15_'+o.name;act.use_fake_user=True
        for fc in act.fcurves:
            assert not fc.modifiers
            for k in fc.keyframe_points:
                assert k.interpolation=='LINEAR'
                k.co.x=mapped(k.co.x);k.handle_left.x=mapped(k.handle_left.x);k.handle_right.x=mapped(k.handle_right.x)
            fc.update()
        owner.animation_data.action=act
        o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
    for o in dependency_names:
        assert all(child.parent!=o for child in imported.values())
        bpy.data.objects.remove(o,do_unlink=True)
    for mesh in set(bpy.data.meshes)-original_meshes:
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    for armature in set(bpy.data.armatures)-original_armatures:
        assert armature.users==0,'Appended armature remains referenced'
        bpy.data.armatures.remove(armature)
    for m in list(bpy.data.materials):
        if m.name not in original_materials:
            assert m.users==int(m.use_fake_user),(m.name,'Non-coalesced dependency');bpy.data.materials.remove(m)
    for image in list(bpy.data.images):
        if image.name not in original_images:
            assert image.users==int(image.use_fake_user),(image.name,'Non-coalesced image dependency');bpy.data.images.remove(image)
    # Append must not import another rig or any hidden character/dependent body.
    assert set(bpy.data.objects)-originals==set(imported.values())
    old_names=[r['object'] for r in rep['native_cloths'][1:]]
    for n in old_names:
        o=bpy.data.objects[n];o.hide_render=True;o.hide_viewport=True
    for o in originals:
        if ('Pendant_' in o.name or 'Conforming_Eagle_Print' in o.name) and not o.hide_render:o.hide_render=True;o.hide_viewport=True
    native_cache=src.parent/('blendcache_'+src.stem)
    new=[]
    for old,r in zip(rep['native_cloths'][1:],records):
        r=dict(r)
        for name,h in r['cache_manifest_sha256'].items():
            assert sha(native_cache/name)==h;shutil.copy2(native_cache/name,cache_dir/name)
        r.update(object=imported[r['object']].name,solver=old.get('solver',old['object']),native_source_clock=src_body['retiming'],native_source_sha256=src_rep['candidate_sha256'],display_mode='Verbatim independent R12 native positions on the unchanged R11 cape clock, mapped by original source phase; no filtering or new simulation',cache_reused_from='R12 native coordinates via R14 frozen displays. Original R12 pendant and conforming-print actions mapped by source phase to the R11 clock.')
        new.append(r)
    rep['native_cloths'][1:]=new
    rep['banner_phase_mapping']={'method':'Independent native banner clock retained; original source phases align with unchanged body/cape clock. No coordinate filtering, goal changes or forced return.','from_clock':src_body['retiming'],'to_clock':body['retiming'],'source_sha256':src_rep['candidate_sha256'],'props':[imported[n].name for n in names[3:]],'source_to_actual_names':{n:o.name for n,o in imported.items()},'assembly_script_sha256':sha(Path(__file__))}
    assert len(bpy.data.materials)==len(original_materials) and len(bpy.data.images)==len(original_images)
    print('## R15 independent banners attached; no additional rig/materials',len(imported),flush=True)
