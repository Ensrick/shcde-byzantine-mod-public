"""Make only our test changes reviewable against HEAD; retain pending combat tests."""
from pathlib import Path
import difflib, subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
name='runtime/hoplite-balance/checks/Program.cs'
head=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT).decode()
current=(ROOT/name).read_text()
start='        units[0] = Unit(101); units[1] = Unit(102);'
end='    private sealed class FakePlacement'
assert head.count(start)==current.count(start)==1
scoped=head[:head.index(start)]+current[current.index(start):current.index(end)]+head[head.index(end):]
if 'using ByzantinePreview;' not in scoped:
    scoped=scoped.replace('using System;\n','using System;\nusing ByzantinePreview;\n')
scoped=scoped.replace('private static void Main()','private static void Main(string[] arguments)')
needle='        var api = GameUnitManagerAPI.Instance;'
assert scoped.count(needle)==1
if 'NativeSpeedChecks.Check(arguments[0])' not in scoped:
    scoped=scoped.replace(needle,'        if (arguments.Length > 0) NativeSpeedChecks.Check(arguments[0]);\n'+needle)
patch=''.join(difflib.unified_diff(head.splitlines(True),scoped.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
(HERE/'checks_integration.patch').write_text(patch)
print('Prepared own movement/gait/native-table test hunks; pending combat-test changes excluded')
