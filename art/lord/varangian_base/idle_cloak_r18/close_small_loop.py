"""Explicit bounded position-only closure; retain untouched native sample archive."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
root=Path('C:/CodexArtBackups/lord-varangian/idle_cloak_r18');source=Path(bpy.data.filepath);native=root/'native_v4/native_samples.npz';d=np.load(native);raw=d['review_positions'];pins=d['pins'];delta=raw[0]-raw[-1];gap=float(np.linalg.norm(delta,axis=1).max())
assert gap<=.008,('Native loop gap exceeds this new-garment candidate bound',gap)
pin_gap=float(np.linalg.norm(delta[pins],axis=1).max());assert pin_gap<.00001,('Original body/pin loop does not close',pin_gap)
delta[pins]=0;closed=raw.copy();begin=144
for i in range(begin,181):
 t=(i-begin)/(180-begin);w=t*t*t*(10+t*(-15+6*t));closed[i]+=w*delta
assert np.array_equal(closed[:begin+1],raw[:begin+1]);assert np.array_equal(closed[:,pins],raw[:,pins])
out=root/'loop_v4';assert not out.exists();out.mkdir()
obj=bpy.data.objects['Lord_R18_Idle_Native_Cloth_Replay']
for i,v in enumerate(closed):obj.data.shape_keys.key_blocks[f'Native frame {660+i}'].data.foreach_set('co',v.ravel())
obj['cloth_display_derivation']='R18 explicit6mm position-only closing correction over final0.6s; source native untouched; not global velocity/C1 closure.'
bpy.context.scene.frame_set(660);bpy.context.view_layer.update();candidate=out/'Lord_Idle_Cloak_R18_POSITION_CLOSED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
np.savez_compressed(out/'review_samples.npz',review_positions=closed,source_positions=raw,pins=pins,source_native_archive=str(native))
result=dict(status='PROPOSED loop derivation; saved contacts/visual review pending',source_candidate=str(source),source_candidate_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),raw_native_archive=str(native),raw_native_sha256=hashlib.sha256(native.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),maximum_correction_m=gap,original_pin_endpoint_gap_m=pin_gap,final_loop_position_gap_m=float(np.linalg.norm(closed[0]-closed[-1],axis=1).max()),frames_preserved=[660,804],correction_frames=[804,840],pins_unchanged=True,scope='Explicit derived display geometry, not unaltered native simulation. Original body/actions/materials unchanged; native raw arrays preserved. Position-only closure, not global velocity/C1 closure. No sprites/install.')
(out/'closure.json').write_text(json.dumps(result,indent=2));print('## R18 loop derivation',json.dumps(result),flush=True)
