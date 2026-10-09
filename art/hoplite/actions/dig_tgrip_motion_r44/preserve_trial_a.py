"""Preserve failed exact native evidence before narrowly repairing loop closure."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;OUT=(H/'out').resolve()
for n in ('hoplite_tgrip_motion.blend','motion_native.json','saved_motion_checks.json','cycle.json'):
 p=H/n if n=='cycle.json' else OUT/n
 if not p.exists():continue
 target=OUT/(p.stem+'_a'+p.suffix)
 assert target.resolve().is_relative_to(OUT) and not target.exists()
 target.write_bytes(p.read_bytes())
print('Failed A copied; original pose remains immutable.')
