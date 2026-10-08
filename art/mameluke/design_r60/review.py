"""Review the chosen rigid bow-case fit through complete approved motion."""
from pathlib import Path
import json,hashlib,sys
sys.dont_write_bytecode=True
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
source=H/'probe.py';code=source.read_text()
marker='# Compare the same full-draw native cameras before/after'
assert code.count(marker)==1
v={'__file__':str(source),'__name__':'mameluke_r60_fitting_helpers'}
exec(compile(code.split(marker)[0],str(source),'exec'),v)
e=v['e'];x=v['x'];g=v['g'];O=v['O'];shift=v['shift'];measure=v['measure']
parts=v['parts'];straps=v['straps'];rig=v['rig'];env=v['env']
candidate=json.loads((H/'candidate_receipt.json').read_text());d=candidate['shift_mm']/1000
assert 0<d<=.06
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def signature(ob):
    data=ob.data
    if ob.type=='MESH':geom=[[list(p.co) for p in data.vertices],[list(p.vertices) for p in data.polygons]]
    else:geom=[[[list(p.co) for p in sp.points],[list(p.co) for p in sp.bezier_points]] for sp in data.splines]
    return sha_text(json.dumps(dict(geometry=geom,materials=[p.name for p in data.materials])))
sha_text=lambda t:hashlib.sha256(t.encode()).hexdigest()
shift(0);signatures={o.name:signature(o) for o in parts}
checks=[];frames={};protection=[]
def checked_pose(mode,index=None,gallop_phase=None):
    shift(0)
    if gallop_phase is None:e['pose'](0,index,mode)
    else:x['pose'](0,gallop_phase*.8/32,'riding',upper_override=e['upper'](0,54))
    trees={o:g['mesh_tree'](o) for o in v['targets']()}
    before=measure(trees)
    matrices={o.name:np.array(o.matrix_world).copy() for o in bpy.context.scene.objects}
    anchors={o.name:list(o.data.splines[0].points[0].co) for o in straps}
    rotations={o.name:np.array(o.matrix_basis.to_3x3()).copy() for o in parts}
    shift(d);after=measure(trees)
    added={n:k for n,k in after['contacts'].items() if k>before['contacts'].get(n,0)}
    assert not added,('New crossing',mode,index,gallop_phase,added)
    assert env['lance'].hide_render
    assert all(np.array_equal(matrices[o.name],np.array(o.matrix_world)) for o in bpy.context.scene.objects if o not in parts),'Unrelated object moved'
    assert all(list(o.data.splines[0].points[0].co)==anchors[o.name] for o in straps),'Strap anchor moved'
    assert all(np.array_equal(rotations[o.name],np.array(o.matrix_basis.to_3x3())) for o in parts),'Case angle/scale changed'
    assert all(signature(o)==signatures[o.name] for o in parts),'Case shape/material changed'
    moved={o.name:float(np.linalg.norm(np.array(o.matrix_world)[:3,3]-matrices[o.name][:3,3])) for o in parts}
    assert all(abs(k-d)<2e-6 for k in moved.values()),('Actual shift mismatch',moved,d)
    row=dict(mode=mode,index=index,gallop_phase=gallop_phase,before=before,after=after,world_translation_m=moved,lance_hidden=True)
    checks.append(row)
    protection.append(dict(unrelated_transforms_unchanged=True,case_shape_material_angle_scale_unchanged=True,strap_anchors_unchanged=True))
    return row
for phase in range(32):checked_pose('riding',gallop_phase=phase)
print('## R60 all 32 native gallop phases checked',flush=True)
for mode in ('stationary','riding'):
    for index in range(0,121,3):
        checked_pose(mode,index=index)
        if index<120:
            for view in ('game','side'):
                p=O/'motion'/mode/view/f'{index:03d}.png';g['shoot'](p,view,384);frames[str(p)]=sha(p)
    print('## R60 complete case-fit action rendered',mode,flush=True)
assert all(sha(p)==h for p,h in env['frozen'].items()),'Approved source changed'
receipt=dict(shift_mm=d*1000,checks=checks,protection=protection,frames=frames,protected_sources=env['frozen'],case_signatures=signatures,author_review='pending',installed=False,scope='128 all-aim phase probes plus 32 native gallop phases and 82 complete forward-shot samples. Surface crossing counts and unsigned horse proximity; no continuous containment certification. Current shooting assembly has an empty bow case; stored-bow fit is not tested here.')
(H/'review_receipt.json').write_text(json.dumps(receipt,indent=2))
e['pose'](0,0,'riding');shift(d)
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R60_Bow_Case_Flank.blend'))
print('## R60 fit review complete',len(checks),'additional checked samples',len(frames),'native frames',flush=True)
