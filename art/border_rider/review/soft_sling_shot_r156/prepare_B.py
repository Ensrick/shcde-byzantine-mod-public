"""Freeze the failed continuous-clock result and make a denser guarded candidate."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((O/'saved_audit.json').read_bytes())
assert not a['numeric_carry_pass'] and len(a['hard_lance_body_horse_hits'])==4
files=['build.py','audit.py','render.py','compose.py','build_A.json','saved_audit.json','native_render.json']
files += [p.name for p in O.glob('forward_*.gif')]+[p.name for p in O.glob('forward_*.jpg')]
incident={'baseline_source':a['source_sha256'],'observed':'Integer phases are clear, but interpolation crosses original torso/arm at 755.5, 782.5,785.5. Do not accept A.','cause':'Pole choices were guarded only at integer source phases, not between them.','severity':'Visible source geometry defect','preserved_files':{n:sha(O/n) for n in files},'correction':'Half-frame source equipment sampling, adjacent quarter-phase hard-body guard, 2mm BVH margin, explicit matching absolute-key times. Same full saved-source audit plus quarter phases throughout.','scope':'One stationary forward shot; no actor/horse/fist/cape/material edits; no game or install.'}
(O/'CONTINUOUS_CLOCK_FAILURE_A.json').write_text(json.dumps(incident,indent=2)+'\n',encoding='utf-8')
s=(O/'build.py').read_text(encoding='utf-8')
s=s.replace("k.interpolation='KEY_LINEAR'","k.interpolation='KEY_LINEAR';k.frame=i*5.0")
s=s.replace("for j in range(120):\n read.frame(691+j);", "for j in range(241):\n phase=691+j*.5\n read.frame(phase);")
s=s.replace("hard=[p for p in parts if p[0] in hard_names];assert len(hard)==9", "hard=[p for p in parts if p[0] in hard_names];assert len(hard)==9\n for nearby in (max(691,phase-.25),min(811,phase+.25)):\n  read.frame(nearby)\n  for name in hard_names:\n   q,t=geo.world(bpy.data.objects[name]);hard.append((name,BVHTree.FromPolygons(q,t,all_triangles=True,epsilon=.002),q.min(0)-.002,q.max(0)+.002))\n read.frame(phase)")
s=s.replace("axes=[base,wanted]", "axes=[base,wanted]\n if previous is not None:\n  for mix in (.08,.16,.25,.5):\n   a=previous*(1-mix)+wanted*mix;a/=np.linalg.norm(a);axes.append(a)\n  axes.append(previous)")
s=s.replace("axis=base if j==0 else min(valid,key=lambda q:q[0])[1]", "axis=min(valid,key=lambda q:q[0])[1]\n if j==0:\n  assert any(np.linalg.norm(a-base)<1e-7 for _,a in valid),'Approved starting pose not body-clear with margin'\n  axis=base")
s=s.replace("('No bounded right-side complete-body-clear carry',691+j)","('No bounded right-side complete-body-clear carry',phase)")
s=s.replace("'frame':691+j","'frame':phase").replace("'## R156 FRAME',691+j","'## R156 FRAME',phase")
s=s.replace("Border_Rider_Forward_Soft_Sling_R156A.blend","Border_Rider_Forward_Soft_Sling_R156B.blend").replace("captured_gear_A.npz","captured_gear_B.npz").replace("build_A.json","build_B.json")
# Reference remains numerically identical; avoid replacing the preserved A cache.
s=s.replace("approved_sling_reference.npz","approved_sling_reference_B.npz")
(O/'build_B.py').write_text(s,encoding='utf-8')
s=(O/'audit.py').read_text(encoding='utf-8').replace('build_A.json','build_B.json').replace('saved_audit.json','saved_audit_B.json')
s=s.replace("sorted(set([691+i/2 for i in range(241)]+[f+q for f in (691,721,751,781,810) for q in (.25,.75)]))", "[691+i/4 for i in range(481)]")
(O/'audit_B.py').write_text(s,encoding='utf-8')
s=(O/'render.py').read_text(encoding='utf-8').replace('build_A.json','build_B.json').replace('render_A','render_B').replace('native_render.json','native_render_B.json')
(O/'render_B.py').write_text(s,encoding='utf-8')
s=(O/'compose.py').read_text(encoding='utf-8').replace('native_render.json','native_render_B.json').replace("+'.gif'","+'_B.gif'").replace("+'_decoded.jpg'","+'_decoded_B.jpg'").replace('forward_shoot_close_phases.jpg','forward_shoot_close_phases_B.jpg')
(O/'compose_B.py').write_text(s,encoding='utf-8')
print('A source/media frozen. Separate B scripts prepared; original actors untouched.')
