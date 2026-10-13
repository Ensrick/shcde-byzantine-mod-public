"""Fetch bounded Blender 4.4 primary-source control evidence (read-only)."""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

urls = {
    "rna_cloth": "https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/makesrna/intern/rna_cloth.cc",
    "cloth": "https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc",
    "mass_spring": "https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/physics/intern/BPH_mass_spring.cc",
    "implicit": "https://raw.githubusercontent.com/blender/blender/v4.4.0/intern/cloth_solver/implicit_blender.cc",
}
terms = {
    "rna_cloth": ('"mass"', '"air_damping"', '"bending_damping"', '"tension_damping"'),
    "cloth": ('sim_parms->mass', 'bending_damping'),
    "mass_spring": ('bending_damping', 'tension_damping', 'air_damping'),
    "implicit": ('bending_damping', 'tension_damping', 'air_damping', 'angular_bending'),
}
result = {}
for key, url in urls.items():
    try:
        text = urllib.request.urlopen(url, timeout=20).read().decode()
    except Exception as error:
        result[key] = {"url": url, "error": str(error)}
        continue
    lines = text.splitlines()
    spans = []
    for i, line in enumerate(lines):
        if any(term in line for term in terms[key]):
            lo, hi = max(0, i-2), min(len(lines), i+11)
            spans.append({"first_line": lo+1, "last_line": hi, "text": "\n".join(lines[lo:hi])})
    result[key] = {"url": url, "source_sha256": hashlib.sha256(text.encode()).hexdigest(),
                   "matched_source_spans": spans}
path = Path(sys.argv[1])
assert not path.exists()
path.write_text(json.dumps(result, indent=2)+"\n")
print(json.dumps(result, indent=2))
