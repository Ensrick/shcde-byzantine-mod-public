"""Preserve two failed runners; fix capture scope and use identical streaming SHA."""
import shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];p=O/'build_B.py';s=p.read_text(encoding='utf-8')
shutil.copy2(p,O/'build_B_before_capture_guard.py');shutil.copy2(R/'art/varangian/_scratch/logs/br_r156_forward_D.err',O/'build_B_memory_error.txt')
old="  axis=base;previous=axis;guides.append(np.array([bottom,bottom+axis]));p,bf,c,cf,info=make_band(bottom,axis,rot,off);bands.append(p);cuffs.append(c);motion.append({'frame':phase,'bottom':bottom.tolist(),'axis':axis.tolist(),**info})"
assert s.count(old)==1
s=s.replace(old,"  axis=base\n previous=axis;guides.append(np.array([bottom,bottom+axis]));p,bf,c,cf,info=make_band(bottom,axis,rot,off);bands.append(p);cuffs.append(c);motion.append({'frame':phase,'bottom':bottom.tolist(),'axis':axis.tolist(),**info})\n assert len(guides)==len(bands)==len(cuffs)==len(motion)==j+1,'Missing complete capture sample'")
guard="assert len(guides)==len(bands)==len(cuffs)==len(motion)==241,'Incomplete forward clock'\n"
s=s.replace("np.savez_compressed(O/'_work/captured_gear_B.npz'",guard+"np.savez_compressed(O/'_work/captured_gear_B.npz'",1)
p.write_text(s,encoding='utf-8')
# This replaces only the hash function in the current isolated Blender module.
# Exact SHA256 remains unchanged; shared helper source files are not edited.
helper="from streaming_hash import install_streaming_sha\ninstall_streaming_sha(read)\n"
for filename,anchor in (('build_B.py','O.joinpath'),('audit_B.py','row=json.loads'),('render_B.py','row=json.loads')):
 q=O/filename;t=q.read_text(encoding='utf-8');assert 'install_streaming_sha' not in t;t=t.replace(anchor,helper+anchor,1);q.write_text(t,encoding='utf-8')
print('Exact streaming SHA and per-phase/full-clock capture assertions inserted.')
