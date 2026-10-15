"""Local positional-priority variant; never modify the preserved R27 solver."""
from pathlib import Path

source = Path(__file__).resolve().parent.parent / 'foot_attacks_r27/arm_target.py'
code = source.read_text()
edits = {
    'error + .6 * sum(changes)': 'error + .04 * sum(changes)',
    'max(changes) > math.radians(12)': 'max(changes) > math.radians(6)',
}
for before, after in edits.items():
    assert code.count(before) == 1
    code = code.replace(before, after)
namespace = dict(__file__=str(source), __name__='r28_native_positional_arm')
exec(compile(code, str(source), 'exec'), namespace)
ClosestArmTarget = namespace['ArmTarget']
