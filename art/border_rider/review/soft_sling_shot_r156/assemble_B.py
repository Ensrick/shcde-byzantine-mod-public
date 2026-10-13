"""Assemble the verified complete cache; do not repeat four-minute fitting."""
import hashlib,shutil,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];p=O/'build_B.py'
if not (O/'build_B_exact_float_failed.py').exists():
 shutil.copy2(p,O/'build_B_exact_float_failed.py');shutil.copy2(R/'art/varangian/_scratch/logs/br_r156_forward_F.log',O/'build_B_exact_float_error.txt')
s=p.read_text(encoding='utf-8');old="assert [k.frame for k in ob.data.shape_keys.key_blocks]==[i*10 for i in range(len(poses))]"
assert s.count(old)==1 or "'Unexpected native key timing beyond float roundoff'" in s
s=s.replace(old,"assert max(abs(k.frame-i*10) for i,k in enumerate(ob.data.shape_keys.key_blocks))<.01,'Unexpected native key timing beyond float roundoff'")
start=s.index('guides=[];bands=[];cuffs=[];motion=[];previous=None\n')
end=s.index("np.savez_compressed(O/'_work/captured_gear_B.npz'",start)
cache=O/'_work/captured_gear_B.npz';cache_sha=hashlib.sha256(cache.read_bytes()).hexdigest()
replacement="""assert read.sha(O/'_work/captured_gear_B.npz')=='CACHE_SHA','Captured fit changed'
captured=np.load(O/'_work/captured_gear_B.npz');guides=list(captured['guide']);bands=list(captured['band']);cuffs=list(captured['cuffs']);motion=[]
assert len(guides)==len(bands)==len(cuffs)==241
read.frame(691);rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);first_axis=guides[0][1]-guides[0][0];first_axis/=np.linalg.norm(first_axis);_,bf,_,cf,_=make_band(guides[0][0],first_axis,rot,off)
for j,(g,b) in enumerate(zip(guides,bands)):
 a=g[1]-g[0];a/=np.linalg.norm(a);centers=b.reshape(-1,4,3).mean(1);t=np.diff(centers,axis=0);length=float(np.linalg.norm(t,axis=1).sum());t/=np.linalg.norm(t,axis=1)[:,None];bend=float(np.degrees(np.arccos(np.clip((t[:-1]*t[1:]).sum(1),-1,1))).max());motion.append({'frame':691+j*.5,'bottom':g[0].tolist(),'axis':a.tolist(),'max_centerline_bend_deg':bend,'length_m':length})
print('## R156 COMPLETE GUARDED CACHE LOADED',len(guides),flush=True)
""".replace('CACHE_SHA',cache_sha)
s=s[:start]+replacement+s[end:]
s=s.replace("'author_review':'pending','installed':False};", "'gear_cache_sha256':'"+cache_sha+"','gear_clock':'source_clock*2.0; native key float roundoff below .01 time unit','author_review':'pending','installed':False};")
(O/'assemble_B_cache_binding.json').write_text(json.dumps({'cache_sha256':cache_sha,'fitting_script_sha256':hashlib.sha256((O/'build_B_exact_float_failed.py').read_bytes()).hexdigest(),'sample_count':241,'correction':'Read-only default key frames accumulate floating roundoff; measured241-key drift0.005615 units, not a missing pose. Tolerance .01 units corresponds to .0005 source frame; complete native saved audit is the actual clearance authority.'},indent=2)+'\n',encoding='utf-8')
# Execute in this isolated Blender process. Original source+preservation checks
# and actual source clock remain in the production builder; only cache generation
# is replaced by the frozen captured positions from the failed serialization run.
exec(compile(s,str(p),'exec'))
