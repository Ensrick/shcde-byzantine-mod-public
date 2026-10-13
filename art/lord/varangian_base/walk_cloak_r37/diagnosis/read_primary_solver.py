"""Blender 4.4 native spring/damping source evidence, narrow bounded excerpts."""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

sources = {
    "spring_dispatch": "https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc",
    "implicit_forces": "https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/simulation/intern/implicit_blender.cc",
}
terms = ("bending_damping", "tension_damp", "compression_damp", "shear_damp", "Cvi",
         "avg_spring_len", "force_spring_linear", "force_spring_bending", "force_air_drag")
result = {}
for key, url in sources.items():
    raw = urllib.request.urlopen(url,timeout=30).read()
    lines = raw.decode().splitlines()
    matches = []
    for index,line in enumerate(lines):
        if any(term in line for term in terms):
            lo,hi = max(0,index-5),min(len(lines),index+13)
            matches.append({"line":index+1,"first_line":lo+1,"last_line":hi,
                "text":"\n".join(lines[lo:hi])})
    result[key] = {"url":url,"source_sha256":hashlib.sha256(raw).hexdigest(),
                   "matches":matches}
out=Path(sys.argv[1]);assert not out.exists()
out.write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
