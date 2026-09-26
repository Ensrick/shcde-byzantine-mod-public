import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outfit_common import build

args = sys.argv[sys.argv.index('--') + 1:]
assert len(args) == 1, args
build(args[0])
