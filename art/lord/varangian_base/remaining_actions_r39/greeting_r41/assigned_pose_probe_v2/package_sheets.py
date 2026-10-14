"""Original full-size keypose rows, explicitly assigned poses from failed producer."""
from adapter import PROBE,load
p = load('_r41_assigned_sheets',PROBE/'package_sheets.py')
if __name__ == '__main__': p.main()
