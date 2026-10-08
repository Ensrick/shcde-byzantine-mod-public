"""Bounded analytic workspace with a less banked/forward chest.

Uses the source-frozen guard and actual geometry in the recorded base probe.
This wrapper changes only the explicitly named context construction and fresh
output names. No motion, range changes, finger fitting, or source scene writes.
"""
from pathlib import Path

H = Path(__file__).resolve().parent
source = (H / 'out/neutral_workspace.py').read_text(encoding='utf-8')
source = source.replace("H=Path(__file__).resolve().parent.parent;", "H=Path(__file__).resolve().parent;")
source = source.replace('>38', '>100').replace('<32', '<95')
begin = source.index("family(f0['l'],f0['r'],'both_exact_neutral_forearm')")
end = source.index('for p,digest in pins.items():', begin)
source = source[:begin] + '''
original_base={n:M.copy() for n,M in BASE.items()}
original_world={n:M.copy() for n,M in WORLD.items()}
torso_frame=Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up'])
back_axis=torso_frame.col[1].to_3d().normalized()
left_axis=torso_frame.col[0].to_3d().normalized()
for bank,pitch in ((20,0),(20,-10),(20,-20),(10,-10),(0,-20)):
 for n,M in original_base.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update()
 for axis,deg in ((back_axis,bank),(left_axis,pitch)):
  M=W@pb['spine_01'].matrix; pivot=M.translation.copy()
  Q=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-pivot)
  pb['spine_01'].matrix=W.inverted()@Q@M
  bpy.context.view_layer.update()
 BASE={n:p.matrix_basis.copy() for n,p in pb.items()}
 S0={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
 family(f0['l'],f0['r'],'chest_bank_'+str(bank)+'_pitch_'+str(pitch))
 if wins or time.monotonic()-t0>100:break
''' + source[end:]
source = source.replace("out=H/'out/neutral_workspace.json'", "out=H/'out/chest_straightening.json'")
source = source.replace("saved=H/'out/neutral_workspace.blend'", "saved=H/'out/chest_straightening.blend'")
exec(compile(source, str(Path(__file__)), 'exec'))
