"""Print a preview unit module's name, carrier file, highest slot, blocks and inputs as JSON (system Python).

  py -3.13 -B runtime/preview/tools/unit_info.py vanguard
"""
import importlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
unit = importlib.import_module(f"unit_{sys.argv[1]}")
print(json.dumps({"unit": unit.UNIT, "file": unit.FILE, "maxSlot": unit.MAX_SLOT, "blocks": list(unit.BLOCKS),
                  "inputs": list(unit.INPUTS)}))
