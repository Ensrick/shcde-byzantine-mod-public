"""Fresh R40 entry authority around unchanged greeting contact predicates."""
import importlib.util,json,sys,hashlib
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5]
LEGACY=OWN.parents[1]/'greeting';MAP=OWN.parents[1]/'mapping_review'
sys.path[:0]=[str(LEGACY),str(MAP)]
import capture_contact_v3 as base
import capture_contact_v7 as capture_bank
from capture_native_provenance import capture as capture_provenance
from contact_points_v2 import corrected_points
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SPEC=None;CURRENT=None;INITIAL=None

def load(name,path,text=None,extra=None):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    if extra:module.__dict__.update(extra)
    sys.modules[name]=module
    if text is None:spec.loader.exec_module(module)
    else:exec(compile(text,str(path),'exec'),module.__dict__)
    return module

def configure(spec):
    global SPEC
    SPEC=spec;capture_bank.original_source_metadata=current_metadata

def current_metadata(gk):
    global CURRENT,INITIAL
    assert bpy.context.scene.frame_current==0 and sha(bpy.data.filepath)==SPEC['source_sha256']
    out=Path(SPEC['out']);names=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
    CURRENT=capture_provenance(out/'source_provenance',SPEC['source'],SPEC['source_sha256'],names)
    old=json.loads(Path(SPEC['legacy_provenance']).read_text());old_rows={r['name']:r for r in old['objects']};new_rows={r['name']:r for r in CURRENT['objects']}
    assert old_rows.keys()==new_rows.keys(),'Current model surface set differs from protected source'
    changes=[]
    with np.load(old['npz'],allow_pickle=False) as a,np.load(CURRENT['npz'],allow_pickle=False) as b:
        for name,row in new_rows.items():
            prior=old_rows[name];assert row['group_names']==prior['group_names'],name
            for tail in ('raw_points','raw_triangles','raw_polygon_ids','raw_triangle_material_ids','raw_weights'):
                assert np.array_equal(b[row['prefix']+'_'+tail],a[prior['prefix']+'_'+tail]),('Original raw geometry/skin changed',name,tail)
            if row['materials']!=prior['materials']:changes.append(name)
        assert sorted(changes)==sorted('Lord_R30_Scale_'+p+'_'+s for p in ('shoulder','upper','lower') for s in ('l','r')),'Unexpected material-slot lineage'
    # Fresh current-pose data, not relabeled old frame240 world arrays.
    metadata={name:base.mesh_metadata(bpy.data.objects[name]) for name in base.NAMES}
    surfaces={name:gk.world_mesh(bpy.data.objects[name]) for name in base.NAMES}
    trees={name:BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True) for name,(v,t) in surfaces.items()}
    pairs={a+'/'+b:[list(p) for p in sorted(trees[a].overlap(trees[b]))] for a in base.NAMES[:6]+base.NAMES[10:] for b in base.NAMES[6:10] if a!=b}
    rigs={name:bpy.data.objects[name] for name in base.RIGS}
    INITIAL={'rigs':{name:{p.name:np.asarray(p.matrix_basis).copy() for p in rig.pose.bones} for name,rig in rigs.items()},
             'visible':{name:gk.world_mesh(bpy.data.objects[name]) for name in names}}
    proof={'source_sha256':SPEC['source_sha256'],'frame':0,'legacy_source_sha256':old['source_sha256'],
        'all_original_raw_points_topology_weights_groups_exact':True,'permitted_material_slot_objects':changes,
        'fresh_provenance_sha256':sha(out/'source_provenance/SOURCE_PROVENANCE.json'),'fresh_arrays_sha256':CURRENT['npz_sha256'],
        'limits':'World/deformed entry pose measured fresh; old source world matrices are not reused or certified equal.'}
    (out/'CURRENT_SOURCE_PROOF.json').write_text(json.dumps(proof,indent=2)+'\n')
    source=LEGACY/'greeting_critical_v8.py';text=source.read_text()
    lines=text.splitlines();replacements={'PROVENANCE = ':"PROVENANCE = Path(_current_provenance)",
        'PROVENANCE_SHA = ':"PROVENANCE_SHA = _current_provenance_sha",'NPZ_SHA = ':"NPZ_SHA = _current_npz_sha"}
    for prefix,new in replacements.items():
        ids=[i for i,line in enumerate(lines) if line.startswith(prefix)];assert len(ids)==1;lines[ids[0]]=new
    ids=[i for i,line in enumerate(lines) if line.startswith('        helper = Path(')];assert len(ids)==1
    lines[ids[0]]="        helper = Path(_repository)/'art/lord/varangian_base/cape_arms_r38/fold002_audit/full121/audit.py'"
    text='\n'.join(lines)+'\n';assert text.count("self.meta['source_sha256'] == '"+old['source_sha256']+"'")==1
    text=text.replace("self.meta['source_sha256'] == '"+old['source_sha256']+"'","self.meta['source_sha256'] == _current_source_sha")
    target="        self.intersection_points = namespace['points']"
    assert text.count(target)==1;text=text.replace(target,'        self.intersection_points = _corrected_points(helper)')
    load('greeting_critical_v8',source,text,dict(_current_provenance=str(out/'source_provenance/SOURCE_PROVENANCE.json'),
        _current_provenance_sha=proof['fresh_provenance_sha256'],_current_npz_sha=CURRENT['npz_sha256'],_repository=str(REPO),_current_source_sha=SPEC['source_sha256'],_corrected_points=corrected_points))
    return dict(phase=0,source_sha256=SPEC['source_sha256'],fresh_provenance=proof,native_original_bvh_triangle_pairs=pairs,
        source_joints=base.joint_frames(),rest={name:{b.name:dict(matrix=base.matrix(b.matrix_local),parent=b.parent.name if b.parent else None) for b in rig.data.bones} for name,rig in rigs.items()},raw=metadata,
        limitations='Fresh current-frame0 authority; inherited original triangles/skin proved separately. Contact counts are diagnostic, not clearance acceptance.')

def endpoints(gk,body,arms):
    rows=[]
    for frame in (0,282):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        basis=max(float(np.max(np.abs(np.asarray(p.matrix_basis)-INITIAL['rigs'][rig.name][p.name]))) for rig in (body,arms) for p in rig.pose.bones)
        geometry=0.
        for name,(old_v,old_t) in INITIAL['visible'].items():
            v,t=gk.world_mesh(bpy.data.objects[name]);assert np.array_equal(t,old_t),('Endpoint face identity',name)
            geometry=max(geometry,float(np.max(np.abs(v-old_v))) if len(v) else 0.)
        assert basis<3e-6 and geometry<3e-6,('Approved paired carry endpoint differs',frame,basis,geometry)
        rows.append(dict(frame=frame,complete_body_arm_basis_max_error=basis,all_visible_geometry_max_error_m=geometry))
    p=Path(SPEC['out'])/'PAIRED_ENDPOINT_PROOF.json';p.write_text(json.dumps({'status':'PASS actual current complete carry endpoints','rows':rows},indent=2)+'\n')
    return str(p)
