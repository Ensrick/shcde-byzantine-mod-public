"""Strict original-binding, fixed-connectivity and actual 2 mm shell input gate.

Headless Blender source read only. Temporary garment, no native solve or save.
Every base-sheet/shell/rim triangle against all 34 actual equipped surfaces.
"""
from pathlib import Path
import sys
import json
import time
import numpy as np
import bpy

OWN=Path(__file__).resolve().parent
REPO=OWN.parents[4]
sys.path[:0]=[str(OWN),str(REPO/'art/tools')]
import contact_gate_uniform as gate
import fixed_triangle_connectivity as fixed
import gear_kit as gk

GATE_SHA='6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d'
FIXED_SHA='644ef8a542b8eba798ecc92210bb30fedcfb36d1477625584977165919d3ef1f'
GEAR_SHA='b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'

def main():
    started=time.monotonic()
    assert gate.sha(gate.__file__)==GATE_SHA and gate.sha(fixed.__file__)==FIXED_SHA
    assert gate.sha(gk.__file__)==GEAR_SHA
    source=Path(bpy.data.filepath);assert gate.sha(source)==gate.SOURCE_SHA
    root=Path(sys.argv[-1]);target=root/'exact_gate.json';assert not target.exists()
    fit=json.loads((root/'fit.json').read_text())
    assert gate.sha(root/'input.npz')==fit['input_sha256'] and fit['source_sha256']==gate.SOURCE_SHA
    assert gate.sha(root/'inventory.json')==fit['inventory_sha256']
    base=gate.check_input(root/'input.npz',root/'inventory.json')
    assert base['status']=='PASS',('Initial base sheet contacts',base['total_contact_pairs'])
    with np.load(root/'input.npz',allow_pickle=False) as a:
        data={k:a[k].copy() for k in a.files}
    base['oriented_fixed_connectivity']=fixed.require_fixed_connectivity(data['triangles'],data['faces'])
    inv=json.loads((root/'inventory.json').read_text())
    bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
    actual_surfaces={};actual_array_proof={}
    for entry in inv['surfaces']:
        name,key=entry['name'],str(entry['key'])
        ob=bpy.data.objects.get(name)
        assert ob and ob.type=='MESH' and not ob.hide_render and not ob.hide_viewport and not ob.hide_get()
        vertices,triangles=gk.world_mesh(ob)
        assert np.array_equal(vertices,data['world_'+key]),('Actual source position mismatch',name)
        assert np.array_equal(triangles,data['triangles_'+key]),('Actual source topology mismatch',name)
        actual_surfaces[name]=(vertices,triangles)
        actual_array_proof[name]={'positions_sha256':gate.array_sha(vertices),'triangles_sha256':gate.array_sha(triangles),
                                 'status':'EXACT ORIGINAL SOURCE READBACK'}
    assert set(actual_surfaces)==set(gate.EXPECTED_SURFACE_NAMES)
    mesh=bpy.data.meshes.new('R37 temporary uniform input shell gate')
    mesh.from_pydata(data['positions'].tolist(),[],data['faces'].tolist());mesh.update()
    ob=bpy.data.objects.new('R37 temporary uniform input shell gate',mesh)
    bpy.context.scene.collection.objects.link(ob)
    triangulate=ob.modifiers.new('R37 fixed native fabric diagonals','TRIANGULATE')
    triangulate.quad_method='FIXED';triangulate.ngon_method='CLIP';triangulate.keep_custom_normals=False
    bpy.context.view_layer.update()
    mid,mid_tri=gk.world_mesh(ob)
    fixed.require_fixed_connectivity(mid_tri,data['faces'],'actual evaluated fixed input')
    assert float(np.linalg.norm(mid-data['positions'],axis=1).max())<2e-7
    solid=ob.modifiers.new('R37 two millimetre wool','SOLIDIFY');solid.thickness=.002;solid.offset=0
    bpy.context.view_layer.update()
    shell,shell_tri=gk.world_mesh(ob)
    gate.mesh_arrays(shell,shell_tri,'actual complete 2 mm input shell')
    assert shell.shape==(6512,3) and shell_tri.shape==(13020,3)
    midpoint_error=float(np.linalg.norm((shell[:3256]+shell[3256:])/2-mid,axis=1).max())
    assert midpoint_error<2e-7,('Solidify source pairing changed',midpoint_error)
    source_map=shell_tri%3256
    sheet=np.array([len(set(row))==3 for row in source_map])
    assert sheet.sum()==12528 and (~sheet).sum()==492
    expected=np.concatenate([data['triangles'],data['triangles'][:,[0,2,1]]])
    assert np.array_equal(fixed.canonical_oriented_triangles(source_map[sheet]),fixed.canonical_oriented_triangles(expected))
    upper=np.any(source_map<(gate.UPPER_INTERVALS+1)*gate.COLS,axis=1)
    totals=0;targets={}
    for name,(vertices,triangles) in actual_surfaces.items():
        pairs,broad=gate.bounded_crossings(shell[shell_tri],vertices[triangles])
        upper_pairs={p for p in pairs if upper[p[0]]}
        targets[name]={'contact_pairs':len(pairs),'upper_contact_pairs':len(upper_pairs),
                       'pairs':[list(p) for p in sorted(pairs)],'broadphase_pairs_tested':broad,
                       'positions_sha256':gate.array_sha(vertices),'triangles_sha256':gate.array_sha(triangles)}
        totals+=len(pairs)
    for name,(vertices,triangles) in actual_surfaces.items():
        final_vertices,final_triangles=gk.world_mesh(bpy.data.objects[name])
        assert np.array_equal(vertices,final_vertices) and np.array_equal(triangles,final_triangles)
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(mesh)
    assert gate.sha(source)==gate.SOURCE_SHA and gate.sha(root/'input.npz')==fit['input_sha256']
    base.update(status='PASS' if totals==0 else 'REJECT_SHELL_CONTACT',
                actual_source_readback=actual_array_proof,
                actual_shell={'status':'PASS' if totals==0 else 'REJECT','thickness_m':.002,'offset':0,
                             'modifier_order':['TRIANGULATE FIXED CLIP','SOLIDIFY'],
                             'vertices':len(shell),'triangles':len(shell_tri),'sheet_triangles':int(sheet.sum()),
                             'rim_triangles':int((~sheet).sum()),'positions_sha256':gate.array_sha(shell),
                             'triangles_sha256':gate.array_sha(shell_tri),'source_midpoint_error_m':midpoint_error,
                             'surface_count':34,'total_contact_pairs':totals,'targets':targets,
                             'contact_exemptions':[]},
                recipe_sha256=gate.sha(__file__),fixed_helper_sha256=FIXED_SHA,gear_helper_sha256=GEAR_SHA,
                elapsed_seconds=time.monotonic()-started,native_simulations=0,native_saves=0,
                limits='Static input phase240 only, complete actual base sheet and 2 mm shell including rim. Original source geometry exact readback. Frozen inclusive two-sided segment/triangle helper; no coplanar, inside-volume, self-contact, continuous or animated collision certificate. Native motion and author review remain pending.')
    target.write_text(json.dumps(base,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':base['status'],'base_contacts':base['total_contact_pairs'],
                      'shell_contacts':totals,'shell_vertices':len(shell),'shell_triangles':len(shell_tri),
                      'elapsed_seconds':base['elapsed_seconds']},indent=2),flush=True)
    assert base['status']=='PASS','Actual input shell contact gate failed'

main()
