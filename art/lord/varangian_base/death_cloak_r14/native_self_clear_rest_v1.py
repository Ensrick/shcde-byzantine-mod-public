"""Repair reproduced starting self-crossings, then run unchanged43-support physics."""
from pathlib import Path
import json,hashlib,sys,numpy as np
from mathutils.bvhtree import BVHTree
self_parent=Path(__file__).with_name('native_feasible_shoulders_v1.py')
self_fit=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/rest_self_fit_v1')
self_meta=json.loads((self_fit/'rest_self_fit.json').read_text())
assert self_meta['pass_input'] and self_meta['fixed43_exact'] and self_meta['lower_cape_exact']
assert self_meta['maximum_free_displacement_m']<=.0100001

def setup_self_clear_rest():
    global v,self_clear_receipt
    data=np.load(self_fit/'rest_self_fit.npz');points=data['positions'].astype(np.float32)
    assert len(pins)==43 and np.array_equal(data['fixed'],pins)
    assert np.max(np.linalg.norm(v-data['initial'],axis=1))<1e-6
    assert np.array_equal(points[pins],v[pins]) and np.array_equal(points[1491:2580],v[1491:2580])
    enabled=cl.show_viewport;cl.show_viewport=False
    mask=np.ones(len(v),dtype=bool);mask[pins]=False
    for key in cloth.data.shape_keys.key_blocks:
        coordinates=np.array([tuple(p.co) for p in key.data],dtype=np.float32)
        coordinates[mask]=points[mask];key.data.foreach_set('co',coordinates.ravel())
    cloth.data.vertices.foreach_set('co',points.ravel());cloth.data.update();v=points
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    actual,tri=gk.world_mesh(cloth);assert np.max(np.linalg.norm(actual-points,axis=1))<1e-7
    tree=BVHTree.FromPolygons(actual.tolist(),tri.tolist(),all_triangles=True)
    pairs=sorted({(a,b) for a,b in tree.overlap(tree) if a<b and not(set(tri[a])&set(tri[b]))})
    assert not pairs,pairs
    probe=bpy.data.objects.new('R14 starting full-shell validation',cloth.data.copy());scene.collection.objects.link(probe);probe.shape_key_clear()
    shell=probe.modifiers.new('Actual2mm initial shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
    bpy.context.view_layer.update();shell_tree=gk.world_bvh(probe)
    contacts={ob.name:len(found) for ob in protected+[helmet_guard] if len(gk.world_mesh(ob)[1]) and (found:=shell_tree.overlap(gk.world_bvh(ob)))}
    assert not contacts,contacts
    bpy.data.objects.remove(probe,do_unlink=True);cl.show_viewport=enabled
    np.savez_compressed(out/'refined_physical_input.npz',rest=v,faces=np.array([list(p.vertices) for p in cloth.data.polygons],dtype=object),
        material_indices=np.array([p.material_index for p in cloth.data.polygons]),uv=np.array([tuple(p.uv) for p in cloth.data.uv_layers.active.data]))
    self_clear_receipt=dict(pass_initial_input=True,original_self_pairs=9,actual_rebuilt_self_pairs=0,actual_shell_body_gear_proxy_contacts=contacts,
        fixed43_exact=True,lower_cape_exact=True,maximum_free_displacement_m=self_meta['maximum_free_displacement_m'],
        fit_sha256=hashlib.sha256((self_fit/'rest_self_fit.npz').read_bytes()).hexdigest(),fit_receipt_sha256=hashlib.sha256((self_fit/'rest_self_fit.json').read_bytes()).hexdigest(),
        scope='Initial free-cloth keys/rest changed by at most6mm;43 actual rigid target trajectories and complete controller unchanged. Full2mm shell/body/gear/helmet-proxy and raw nonadjacent self-contact clear after float32 reconstruction. No simulated output editing or source model changes.')
    (out/'initial_self_clear_input.json').write_text(json.dumps(self_clear_receipt,indent=2))
    print('## Rebuilt starting cloth:9->0 self crossings; full2mm shell/body/gear/proxy clear;43 attachments exact',flush=True)

self_code=self_parent.read_text()
marker="'setup_single_envelope();setup_refined_patch();setup_attachment_springs();setup_feasible_shoulders();'+outer_marker"
assert self_code.count(marker)==1
self_code=self_code.replace(marker,"'setup_single_envelope();setup_refined_patch();setup_attachment_springs();setup_feasible_shoulders();setup_self_clear_rest();'+outer_marker")
exec(compile(self_code,str(self_parent),'exec'),globals())
report.update(initial_self_clear_input=self_clear_receipt,
    physical_input_sha256=hashlib.sha256((out/'refined_physical_input.npz').read_bytes()).hexdigest(),
    scope='Complete native death-cloth candidate from self-clear initial free fabric. Original43 rigid attachment paths/controller, lower cape, topology/UV/material slots and protected body/fists/mace/armour/materials/actions unchanged. Free initial cloth key coordinates change at most6mm; original120 stored key coordinates are no longer claimed identical. Same mass.05,quality48/contact12,sole helmet envelope. No wind/noise, exclusions, projection or solved/display smoothing; full saved and visual review pending; no sprites/export/install.')
report['refined_patch_geometry']['original444_target_and_rest_keys_exact']=False
(out/'report.json').write_text(json.dumps(report,indent=2))
