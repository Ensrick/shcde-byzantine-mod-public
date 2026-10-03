"""R60 collar fitting: actual surface measurements, scoped edit, native cloth."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mantle_waist_r59 as previous
prior=previous.prior
OUT=prior.base.ART/'border_rider/review/mantle_neck_r60'
SOURCE=prior.base.ART/'border_rider/review/mantle_waist_r59'
prior.OUT=OUT
NECK=Vector((-.00027656,-.310719699,2.034544706))

def probe():
    OUT.mkdir(parents=True,exist_ok=True)
    r=json.loads((SOURCE/'receipt.json').read_text());assert prior.base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    scene=bpy.context.scene;scene.frame_set(61)
    native=bpy.data.objects['BR_R58_Mantle | native cloth']
    display=bpy.data.objects['BR_R58_Mantle | baked native cloth display']
    nativeco=np.array([tuple(v.co) for v in native.data.vertices]);finalco=np.array([tuple(v.co) for v in display.data.shape_keys.key_blocks[-1].data])
    upper=next(o for o in bpy.data.objects if o.get('source_object')=='Warrior_Part_Upper')
    co,tr=prior.base.hc.ac.world_mesh(upper)
    ids=np.flatnonzero((co[:,2]>1.99)&(co[:,2]<2.09)&(np.abs(co[:,0])<.17))
    assert len(ids)>25
    report=dict(source=r['candidate'],source_sha256=r['candidate_sha256'],
        neck_frame=list(NECK),visible_neck_region_vertices=len(ids),
        neck_region_bounds=[co[ids].min(axis=0).tolist(),co[ids].max(axis=0).tolist()],
        native_neckline=nativeco[:49].tolist(),settled_neckline=finalco[:49].tolist(),
        native_rows=[dict(row=j,min=nativeco[j*49:(j+1)*49].min(axis=0).tolist(),max=nativeco[j*49:(j+1)*49].max(axis=0).tolist()) for j in range(5)],
        scope='Neck fitting only; no new motion and no library clip substitution')
    (OUT/'source_probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R60 source neck surface',len(ids),'bounds',report['neck_region_bounds'],flush=True)
    print('## R60 source rows',json.dumps(report['native_rows']),flush=True)
    prior.base.rs.setup_render(prior.base.CFG,12);prior.base.rs.setup_lights(prior.base.CFG,prior.base.CFG['lighting']['preset'])
    cam=prior.base.hc.gk.ensure_camera('BR_R60_Neck_Proof')
    for v,d in {'front':(0,1,-.10),'side':(-1,0,-.10),'back':(0,-1,-.10)}.items():
        prior.base.hc.gk.aim_camera(cam,Vector((0,-.22,2.025)),Vector(d),.8)
        prior.base.hc.gk.render_png(cam,OUT/f'neck_before_{v}.png',(600,600))

def build():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    r=json.loads((SOURCE/'receipt.json').read_text());assert prior.base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    snapshot=previous.protected();scene=bpy.context.scene;scene.frame_set(1)
    cape=bpy.data.objects['BR_R58_Mantle | native cloth']
    before=np.array([tuple(v.co) for v in cape.data.vertices])
    upper=next(o for o in bpy.data.objects if o.get('source_object')=='Warrior_Part_Upper')
    tree=prior.base.bm.tree_of([upper]);deltas=[];changed=[];hits=[]
    for i in range(49):
        p=Vector(before[i]);delta=Vector((0,0,0))
        if 6<=i<=42:
            # Fit the actual visible hood/neck at the sewn edge height. Raise
            # only this narrow collar edge slightly, away from shoulder armor.
            z=p.z+.018
            xy=Vector((NECK.x,NECK.y,z));axis=Vector((p.x-NECK.x,p.y-NECK.y,0)).normalized()
            hit,normal,_,_=tree.ray_cast(xy+axis*.8,-axis,.8)
            assert hit is not None,('Missing actual neck surface',i)
            desired=hit+axis*.011;delta=desired-p
            # Do not push an already close edge outward under this correction.
            assert (desired-xy).length <= (p-Vector((NECK.x,NECK.y,p.z))).length+.025
            hits.append(dict(column=i,surface=list(hit),target=list(desired)))
        deltas.append(delta)
    for v in cape.data.vertices:
        j,i=divmod(v.index,49)
        if j>=5 or not 6<=i<=42:continue
        weight=(1-j/5)**1.4
        v.co+=deltas[i]*weight;changed.append(v.index)
    cape.data.update()
    after=np.array([tuple(v.co) for v in cape.data.vertices])
    assert len(changed)==185 and np.array_equal(before[245:],after[245:])
    assert all(np.array_equal(before[j*49+i],after[j*49+i]) for j in range(5) for i in list(range(6))+list(range(43,49)))
    r.update(neck_source=r['candidate'],neck_source_sha256=r['candidate_sha256'],
        correction='Tighter around the neck; preserve waist-length hem and clasp',neck_changed_vertices=changed,
        neck_surface_targets=hits,neckline_width_before_m=float(np.ptp(before[:49,0])),
        neckline_width_after_m=float(np.ptp(after[:49,0])),protected_lower_pattern_vertices=490)
    (OUT/'receipt.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    (OUT/'protected_before.json').write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
    print('## R60 fitted actual neck',len(changed),'vertices; edge width',r['neckline_width_before_m'],'to',r['neckline_width_after_m'],flush=True)
    prior.back_fit(False,'NECK')
    assert previous.protected()==snapshot
    result=json.loads((OUT/'receipt.json').read_text())
    result.update(author_review='pending',coverage='Stationary collar fitting only. 61 native gravity-cloth samples; actual visible neck fitted, lower cut and source body/equipment preserved; no riding/combat retarget or motion approval.',checks_before_slung_spear_refit=False)
    result['settled_hem_z_m']=[float(v[2]) for v in np.load(result['native_samples'])['world'][-1,686:735]]
    (OUT/'receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

def audit():
    r=json.loads((OUT/'receipt.json').read_text());assert prior.base.sha(Path(bpy.data.filepath))==r['candidate_sha256']
    assert previous.protected()==json.loads((OUT/'protected_before.json').read_text())
    assert prior.base.sha(Path(r['neck_source']))==r['neck_source_sha256']
    stored=np.load(r['native_samples'])['world'];display=bpy.data.objects['BR_R58_Mantle | baked native cloth display']
    error=max(float(np.abs(np.array([tuple(v.co) for v in key.data])-stored[i]).max()) for i,key in enumerate(display.data.shape_keys.key_blocks))
    cloth=next(m for m in bpy.data.objects['BR_R58_Mantle | native cloth'].modifiers if m.type=='CLOTH')
    assert error<1e-6 and cloth.point_cache.is_baked
    assert cloth.settings.effector_weights.wind==0 and cloth.settings.effector_weights.turbulence==0
    (OUT/'saved_checks.json').write_text(json.dumps(dict(protected_meshes=len(previous.protected()),source_unchanged=True,
        original_fists_and_body_keys_preserved=True,native_samples=len(stored),native_display_max_error_m=error,
        cache_baked=True,wind=0,turbulence=0,pattern_lower_vertices_preserved=490,clasp_tips_preserved=True,
        final_contacts=r['checks'][-1],author_review='pending',installed=False),indent=2),encoding='utf-8')
    print('## R60 fresh saved audit passed',flush=True)

def render():
    # Existing renderer is reused with a scoped output override, fixed lights,
    # and four identical body cameras. It cannot mutate the source scenes.
    previous.OUT=OUT;previous.render()
    scene=bpy.context.scene;cam=prior.base.hc.gk.ensure_camera('BR_R60_Neck_Proof')
    for v,d in {'front':(0,1,-.10),'side':(-1,0,-.10),'back':(0,-1,-.10)}.items():
        prior.base.hc.gk.aim_camera(cam,Vector((0,-.22,2.025)),Vector(d),.8)
        prior.base.hc.gk.render_png(cam,OUT/f'neck_after_{v}.png',(600,600))
    rr=json.loads((OUT/'render_receipt.json').read_text());rr['images'].update({f'neck_after_{v}.png':prior.base.sha(OUT/f'neck_after_{v}.png') for v in ('front','side','back')})
    (OUT/'render_receipt.json').write_text(json.dumps(rr,indent=2),encoding='utf-8')

def semantic_audit():
    """Bound the workbench comparator to the intended cloth mesh changes.

    Retain its raw failure report; don't turn its all-mesh equality check into
    a false pass when new native cloth coordinates are the requested output.
    """
    sys.path.insert(0,str(prior.base.ART/'reference_workflow/checks'))
    import compare_preservation as comparator
    r=json.loads((OUT/'receipt.json').read_text())
    sources=[Path(r['neck_source']),Path(r['candidate'])]
    expected=[r['neck_source_sha256'],r['candidate_sha256']]
    snapshots=[];pixels=[];unhandled=[]
    allowed=('BR_R58_Mantle | native cloth','BR_R58_Mantle | baked native cloth display')
    for path,h in zip(sources,expected):
        assert prior.base.sha(path)==h
        bpy.ops.wm.open_mainfile(filepath=str(path))
        snap,unsupported=comparator.snapshot('Shared_Humanoid_CC0_Rig')
        for name in allowed:
            assert name in snap['meshes']
            del snap['meshes'][name]
            # The recached display mesh gets a fresh data block name; preserve
            # object parenting and transforms while excluding only that name.
            del snap['object_hierarchy'][name]['data']
        images={}
        for image in bpy.data.images:
            if image.packed_file or len(image.packed_files):continue
            buffer=np.empty(len(image.pixels),dtype=np.float32);image.pixels.foreach_get(buffer)
            assert len(buffer)>0 and np.isfinite(buffer).all(),('Unloaded external texture',image.name)
            images[image.name]=dict(size=list(image.size),pixel_sha256=hashlib.sha256(buffer.tobytes()).hexdigest())
        unresolved=[q for q in unsupported if q['reason']!='unpacked_or_generated_image_pixels_not_hashed']
        snapshots.append(snap);pixels.append(images);unhandled.append(unresolved)
    differences,count=comparator.field_differences(*snapshots)
    passed=count==0 and pixels[0]==pixels[1] and not any(unhandled)
    report=dict(passed=passed,excluded_intended_cloth_meshes=list(allowed),protected_meshes=78,
        named_rest_rig='Shared_Humanoid_CC0_Rig',rest_bones=65,
        noncloth_geometry_materials_hierarchy_and_rig_differences=count,differences=differences,
        external_loaded_texture_pixels_identical=pixels[0]==pixels[1],external_textures=pixels,
        unresolved_coverage=unhandled,raw_workbench_report='art/reference_workflow/cases/br-mantle-neck-r60/preservation.json',
        limitations='No posed rig/constraint or animation approval. Intended cloth data excluded from this guard and checked separately against exact native samples.')
    (OUT/'semantic_preservation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    assert passed,('Unexpected preservation difference',differences)
    assert all(prior.base.sha(p)==h for p,h in zip(sources,expected))
    print('## R60 scoped workbench preservation passed; external loaded texture pixels equal',flush=True)

if __name__=='__main__':
    {'probe':probe,'build':build,'audit':audit,'render':render,'semantic-audit':semantic_audit}[sys.argv[sys.argv.index('--')+1]]()
