"""Small target-safe head/helmet buffer; rendered shell fails closed during bake.

Only those two private outer margins2->3mm change from the48-step elastic
trial. No source model or motion changes. All actual shell contacts are kept.
"""
from pathlib import Path
import hashlib,json,numpy as np
base=Path(__file__).with_name('native_soft_goals_v1.py')
baseline_sha=hashlib.sha256(Path(__file__).with_name('native_soft_resolution_v1.py').read_bytes()).hexdigest()
gate_path=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/soft_resolution_v1/head_helmet_margin_3mm_preflight.json')
margin_gate=json.loads(gate_path.read_text());assert margin_gate['pass_margin'] and margin_gate['samples']==649 and margin_gate['pins']==120 and margin_gate['required_margin_m']==.0065
shell_observations=[];shell_probe=None
def setup_head_margins():
 for name in ['CC0_Head_Only','Lord_Helmet_Cylinder.001']:
  ob=bpy.data.objects['R14 unified collision '+name];assert abs(ob.collision.thickness_outer-.002)<1e-8
  ob.collision.thickness_outer=.003
 print('## Private head/helmet outer3mm; approved input margin6.5mm',flush=True)
def check_native_display_shell(frame,points):
 global shell_probe
 if frame<120 or (frame%10!=0 and frame!=444):return
 if shell_probe is None:
  mesh=bpy.data.meshes.new('R14 checkpoint actual shell mesh');mesh.from_pydata(points.tolist(),[],[list(p.vertices) for p in cloth.data.polygons]);mesh.update()
  shell_probe=bpy.data.objects.new('R14 private actual shell checkpoint',mesh);scene.collection.objects.link(shell_probe);shell_probe.hide_render=True
  shell=shell_probe.modifiers.new('Actual2mm shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
 else:
  shell_probe.data.vertices.foreach_set('co',points.ravel());shell_probe.data.update()
 bpy.context.view_layer.update();tree=gk.world_bvh(shell_probe)
 hits={ob.name:len(tree.overlap(gk.world_bvh(ob))) for ob in protected if len(references[ob.name][0])};hits={n:v for n,v in hits.items() if v}
 minimum=float(gk.world_mesh(shell_probe)[0][:,2].min())
 after,_=gk.world_mesh(cloth);assert np.array_equal(after,points),'Diagnostic mutated native result'
 shell_observations.append(dict(frame=frame,contacts=hits,minimum_z_m=minimum))
 (out/'native_shell_checkpoints.json').write_text(json.dumps(shell_observations,indent=2))
 print('## Actual2mm native shell',frame,'pairs',sum(hits.values()),'z',minimum,flush=True)
 if hits or minimum<-.00001:
  (out/'rejection.json').write_text(json.dumps(dict(state='REJECTED',frame=frame,crossings=hits,minimum_z_m=minimum,reason='Actual2mm display shell fails body/gear/floor during native bake'),indent=2))
  raise RuntimeError('Actual displayed shell failed; retained native checkpoint')
code=base.read_text();marker='edits=[';assert code.count(marker)==1
edits=[('s.quality=24;s.mass=.05;', 's.quality=48;s.mass=.05;'),
       ('c.friction=5','c.friction=5; setup_head_margins()'),
       ("print('## Early native clasp snapshot ready',f,flush=True)","print('## Early native clasp snapshot ready',f,flush=True); check_native_display_shell(f,q)")]
code=code.replace(marker,f'edits={edits!r}+[',1)
exec(compile(code,str(base),'exec'),globals())
report.update(head_helmet_outer_m=.003,input_margin_receipt_sha256=hashlib.sha256(gate_path.read_bytes()).hexdigest(),
              native_quality_steps=48,baseline_resolution_adapter_sha256=baseline_sha,native_actual_shell_checks=shell_observations,
              scope=report['scope']+' Only private head/helmet outer margins2->3mm differ from the rejected48-step elastic trial; actual2mm shell checkpoints also fail closed. No source body or asset edits.')
(out/'report.json').write_text(json.dumps(report,indent=2))
