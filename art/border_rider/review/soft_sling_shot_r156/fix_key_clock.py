import hashlib,json,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
p=O/'build_B.py';s=p.read_text(encoding='utf-8');old="k.interpolation='KEY_LINEAR';k.frame=i*5.0";assert s.count(old)==1
f=O/'build_B_readonly_frame_failed.py';assert not f.exists();shutil.copy2(p,f)
log=R/'art/varangian/_scratch/logs/br_r156_forward_C.log';shutil.copy2(log,O/'build_B_readonly_frame_error.txt')
s=s.replace(old,"k.interpolation='KEY_LINEAR'")
s=s.replace("d.driver.expression='source_clock'","d.driver.expression='source_clock*2.0';assert [k.frame for k in ob.data.shape_keys.key_blocks]==[i*10 for i in range(len(poses))]")
s=s.replace("guide=mesh('R156_Right_Side_Guide'", "np.savez_compressed(O/'_work/captured_gear_B.npz',guide=np.array(guides),band=np.array(bands),cuffs=np.array(cuffs))\nguide=mesh('R156_Right_Side_Guide'")
p.write_text(s,encoding='utf-8')
print('Read-only frame failure preserved. Matching dense gear clock uses actual native key spacing.')
