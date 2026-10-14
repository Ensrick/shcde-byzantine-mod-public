"""Narrow staged greeting bindings; historical model/predicates stay immutable."""
from pathlib import Path
import ast,hashlib,importlib.util,json,sys
import bpy,numpy as np
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5];ACTOR=OWN.parent/'actor';LEGACY=OWN.parents[1]/'greeting'
sys.path[:0]=[str(OWN),str(ACTOR),str(LEGACY),str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
from contact_points_v3 import corrected_points
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def verify(mapping):assert mapping and all(sha(p)==h for p,h in mapping.items()),'Frozen staged actor dependency differs'
def load(name,path,extra=None,text=None):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    if extra:module.__dict__.update(extra)
    sys.modules[name]=module
    if text is None:spec.loader.exec_module(module)
    else:exec(compile(text,str(path),'exec'),module.__dict__)
    return module
def assignments():
    result={}
    for rig in sorted((o for o in bpy.data.objects if o.type=='ARMATURE'),key=lambda o:o.name):
        data=rig.animation_data;action=data.action if data else None;slot=data.action_slot if action else None
        result[rig.name]=None if action is None else {'name':action.name,'slot':None if slot is None else slot.identifier}
    assert len(result)==4;return result
def functions():
    tree=ast.parse((LEGACY/'build_actor_v8.py').read_text());wanted={'req','matrix','pose','put','seals'}
    definitions=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in wanted]
    assert {node.name for node in definitions}==wanted
    scope={};exec(compile(ast.Module(body=definitions,type_ignores=[]),str(LEGACY/'build_actor_v8.py'),'exec'),scope);return scope
def critical_class(provenance):
    provenance=Path(provenance);meta=json.loads(provenance.read_text());source=LEGACY/'greeting_critical_v8.py';text=source.read_text();lines=text.splitlines()
    replace={'PROVENANCE = ':'PROVENANCE = Path(_provenance)','PROVENANCE_SHA = ':'PROVENANCE_SHA = _provenance_sha','NPZ_SHA = ':'NPZ_SHA = _npz_sha'}
    for prefix,value in replace.items():
        ids=[i for i,line in enumerate(lines) if line.startswith(prefix)];assert len(ids)==1;lines[ids[0]]=value
    ids=[i for i,line in enumerate(lines) if line.startswith('        helper = Path(')];assert len(ids)==1
    lines[ids[0]]="        helper = Path(_repository)/'art/lord/varangian_base/cape_arms_r38/fold002_audit/full121/audit.py'"
    text='\n'.join(lines)+'\n'
    old="self.meta['source_sha256'] == '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'";assert text.count(old)==1
    text=text.replace(old,"self.meta['source_sha256'] == _model_source_sha")
    old="        self.intersection_points = namespace['points']";assert text.count(old)==1;text=text.replace(old,'        self.intersection_points = _corrected_points(helper)')
    return load('_r43_current_greeting_critical',source,dict(_provenance=str(provenance),_provenance_sha=sha(provenance),_npz_sha=sha(meta['npz']),_repository=str(REPO),_model_source_sha=meta['source_sha256'],_corrected_points=corrected_points),text).GreetingCritical
def endpoints(gk,entry_bases,provenance):
    meta=json.loads(Path(provenance).read_text());reports=[]
    with np.load(meta['npz'],allow_pickle=False) as arrays:
        for phase in (0,282):
            bpy.context.scene.frame_set(phase);bpy.context.view_layer.update()
            pose_error=max(float(np.max(np.abs(np.asarray(bpy.data.objects[rig].pose.bones[name].matrix_basis)-value))) for rig,bones in entry_bases.items() for name,value in bones.items())
            geometry_error=0.
            for row in meta['objects']:
                v,t=gk.world_mesh(bpy.data.objects[row['name']]);prefix=row['prefix'];old=arrays[prefix+'_evaluated_points_local'];m=np.asarray(row['original_matrix_world']);expected=old@m[:3,:3].T+m[:3,3]
                assert np.array_equal(t,arrays[prefix+'_evaluated_triangles'])
                geometry_error=max(geometry_error,float(np.max(np.abs(v-expected))) if len(v) else 0.)
            assert pose_error<3e-6 and geometry_error<3e-6,('Approved complete carry endpoint differs',phase,pose_error,geometry_error)
            reports.append(dict(frame=phase,complete_body_arm_basis_max_error=pose_error,all_visible_geometry_max_error_m=geometry_error))
    return {'status':'PASS actual current complete carry endpoints','rows':reports}
