"""Freeze exact R33 source, reuse its already verified full-motion hashes."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_guard as nc
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
assert nc.sha(nc.SOURCE)==nc.SOURCE_SHA and Path(nc.bpy.data.filepath)==nc.SOURCE
previous=nc.OLD/'SAVED_NATIVE_AUDIT.json';mfile=nc.OLD/'SAVED_MOTION.json'
r=json.loads(previous.read_text());assert r['status']=='PASS' and r['native_sha256']==nc.SOURCE_SHA
assert nc.sha(previous)=='b883dd0dd137ac9091d6ef58a0ca47c3ddd407c317de801c5462f516d7ae86c0'
s=nc.state();nc.write(out/'state.json',s)
motion=json.loads(mfile.read_text());assert len(motion['phase_sha256'])==241;nc.write(out/'motion.json',motion)
nc.write(out/'receipt.json',{'source':str(nc.SOURCE),'source_sha256':nc.SOURCE_SHA,'state_sha256':nc.sha(out/'state.json'),'motion_sha256':nc.sha(out/'motion.json'),'prior_saved_audit_sha256':nc.sha(previous),'prior_saved_motion_sha256':nc.sha(mfile),'motion_source':'Frozen reopened exact R33 241-phase complete-carry evidence reused rather than recaptured; new saved candidate must match all phases','native_guard_sha256':nc.sha(nc.OWN/'native_guard.py'),'native_saves':0,'order':'Source fields frozen BEFORE new slot edit'})
print('R34 exact source frozen; complete R33 motion evidence pinned',flush=True)
