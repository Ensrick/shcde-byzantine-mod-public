"""Freeze approved native state/motion BEFORE changing its materials."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_check as nc
assert nc.sha(nc.SOURCE)==nc.SOURCE_SHA
assert Path(nc.bpy.data.filepath)==nc.SOURCE
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
state=nc.state();nc.write(out/'state.json',state)
motion=nc.motion();nc.write(out/'motion.json',motion)
assert nc.digest(nc.state())==nc.digest(state),'Source diagnostic changed native state'
nc.write(out/'receipt.json',{'source':str(nc.SOURCE),'sha256':nc.SOURCE_SHA,'state_sha256':nc.sha(out/'state.json'),'motion_sha256':nc.sha(out/'motion.json'),'capture_helper_sha256':nc.sha(nc.OWN/'native_check.py'),'native_saves':0,'order':'SOURCE CAPTURE FROZEN BEFORE CANDIDATE MATERIAL EDIT','coverage':'all meshes/raw attributes/UV/skin/shape keys; original shaders+image bindings; complete writable modifier RNA; all visible evaluated surfaces/normals/topology, all rig pose matrices and mace through241 half phases'})
print('## R33 approved source frozen',flush=True)
