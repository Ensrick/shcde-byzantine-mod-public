"""Original root-granted bounded runner, new assigned-pose adapter only."""
from adapter import PROBE,load
p = load('_r41_assigned_runner',PROBE/'run_probe.py')
if __name__ == '__main__': p.main()
