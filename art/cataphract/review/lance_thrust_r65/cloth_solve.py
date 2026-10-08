"""Fresh soft R58-style cape on R65 captured colliders; caches cannot cross actions."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/soft_melee_cape_r58/solve.py'
code=source.read_text(encoding='utf-8')
old="OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')"
assert code.count(old)==1
code=code.replace(old,"OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_thrust_r65')")
code=code.replace("INPUT = OUT.parent / 'mace_swing_r55'","INPUT = OUT")
insertion=r"""
# Solve distance and collision constraints together. The old ordering completed
# all distance iterations before a final surface projection, stretching the
# collar immediately after its lengths had been solved.
start=source.index('            # collisions: stay above')
end=source.index("        assert np.isfinite(x).all()",start)
collision=source[start:end]
source=source[:start]+source[end:]
needle='            # collisions: stay above'
insert_at=source.index("        assert np.isfinite(x).all()")
# Move the collision block one indentation level into the iteration loop.
source=source[:insert_at]+''.join('    '+line if line.strip() else line for line in collision.splitlines(True))+source[insert_at:]
"""
marker="exec(compile(source, str(SOURCE), 'exec'), {"
assert code.count(marker)==1
code=code.replace(marker,insertion+'\n'+marker)
exec(compile(code,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
