"""New physically simulated cloak from a body-clear3D rest; source body intact.

Only initial free-mantle rest changes. No solved/display motion projection.
Original120 goals, lower cape, materials, UVs, topology, mass, solver and body
remain. Initial actual2mm shell must pass before native physics starts.
"""
from pathlib import Path
import hashlib,json,numpy as np
base=Path(__file__).with_name('native_single_outward_helmet_v2.py')
fit_root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/rest_fit_v4')
fit_meta=json.loads((fit_root/'rest_fit.json').read_text());fit_shell=json.loads((fit_root/'initial_shell_audit.json').read_text())
assert fit_meta['pass_shell'] and fit_shell['pass_shell'] and fit_shell['anchors_exact'] and fit_shell['lower_cape_exact']
assert hashlib.sha256((fit_root/'rest_fit.npz').read_bytes()).hexdigest()==fit_shell['rest_sha256']
fitted=np.load(fit_root/'rest_fit.npz');fit_pins=fitted['pins'];assert len(fit_pins)==120
def apply_fitted_initial_rest(points):
    proposed=fitted['positions'];original=fitted['original']
    assert points.shape==proposed.shape and np.linalg.norm(points-original,axis=1).max()<1e-6
    mask=np.arange(len(points))<1491;mask[fit_pins]=False
    result=points.copy();result[mask]=proposed[mask]
    assert np.array_equal(result[fit_pins],points[fit_pins]) and np.array_equal(result[1491:],points[1491:])
    assert np.linalg.norm(result-points,axis=1).max()<=.03
    return result
def compare_fitted_goals():
    folder=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/shoulder_v1')
    fixture=json.loads((folder/'audited_target_fixture.json').read_text());data=np.load(folder/'audited_target_fixture.npz')
    assert sha(source)==fixture['source_sha256'] and sha(folder/'audited_target_fixture.npz')==fixture['fixture_sha256']
    keys=cloth.data.shape_keys.key_blocks
    actual=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
    assert np.array_equal(np.array(pins),data['pins']) and np.array_equal(actual,data['positions'])
    assert set(pins)==set(fit_pins.tolist()) and all(w==1 for w in actual_pins.values())
    rest_now=np.array([tuple(p.co) for p in keys['Fixed connected fabric rest'].data])
    assert np.linalg.norm(rest_now-v,axis=1).max()<1e-6
    scene.frame_set(120);bpy.context.view_layer.update()
    probe_mesh=cloth.data.copy();probe=bpy.data.objects.new('R14 private initial rest gate',probe_mesh);scene.collection.objects.link(probe);probe.shape_key_clear();probe.hide_render=True
    probe_mesh.vertices.foreach_set('co',gk.world_mesh(cloth)[0].ravel());probe_mesh.update()
    shell=probe.modifiers.new('Actual2mm initial shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
    bpy.context.view_layer.update();tree=gk.world_bvh(probe);hits={}
    for ob in protected:
        if len(references[ob.name][0]):
            pairs=tree.overlap(gk.world_bvh(ob))
            if pairs:hits[ob.name]=len(pairs)
    shell_points,_=gk.world_mesh(probe)
    receipt=dict(pass_initial_shell=not hits,contacts=hits,minimum_z_m=float(shell_points[:,2].min()),
        actual120_goals_exact=True,reference_samples=649,direct_goal_clearance_samples_this_gate=0,
        fitted_rest_sha256=sha(fit_root/'rest_fit.npz'),fit_shell_receipt_sha256=sha(fit_root/'initial_shell_audit.json'),
        maximum_rest_change_m=float(np.linalg.norm(v-fitted['original'],axis=1).max()),
        scope='Actual rebuilt120 goals exactly match previously649-time audited fixture; proposed initial2mm cloak shell versus complete protected body/gear at entry. Only initial free-mantle rest changes; full native/saved/visual action still required.')
    (out/'initial_fitted_rest_gate.json').write_text(json.dumps(receipt,indent=2));assert not hits and receipt['minimum_z_m']>0
    bpy.data.objects.remove(probe,do_unlink=True)
    print('## Actual fitted initial shell clear;120 goals exact',flush=True)
code=base.read_text();marker='lord_outward_code=lord_outward_base.read_text()';assert code.count(marker)==1
edits=[('v,tri=gk.world_mesh(old);assert len(v)==2580','v,tri=gk.world_mesh(old);assert len(v)==2580\nv=apply_fitted_initial_rest(v)'),
       ('compare_fixture_targets()', 'compare_fitted_goals()'),
       ("(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## Unified cloak',f,hi,'pairs',sum(hits.values()),'z',round(float(q[:,2].min()),4),flush=True)",
        "(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## Unified cloak',f,hi,'pairs',sum(hits.values()),'z',round(float(q[:,2].min()),4),flush=True)\n  if f>=lo and hits:\n   (out/'rejection.json').write_text(json.dumps(dict(state='REJECTED',frame=f,crossings=hits,reason='Fitted-rest native cloth still contacts actual body/gear'),indent=2))\n   raise RuntimeError('Native cloth contact gate failed; retained checkpoint and stopped')")]
code=code.replace(marker,f'lord_outward_edits.extend({edits!r})\n'+marker)
exec(compile(code,str(base),'exec'),globals())
report.update(fitted_initial_rest_sha256=sha(fit_root/'rest_fit.npz'),initial_gate_sha256=sha(out/'initial_fitted_rest_gate.json'),
    scope='Complete native connected cloak from separately body-clear3D fitted initial rest; only free mantle rest changed. Original120 goals/lower cape/body/weapon/armour/actions/materials/UV/topology/mass/solver/colliders preserved. No raw/display projection or smoothing, contact exclusions, wind/noise, sprites or install. Full saved and visual gates required.')
(out/'report.json').write_text(json.dumps(report,indent=2))
