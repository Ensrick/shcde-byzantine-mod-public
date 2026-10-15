"""Reuse the actual equipped audit, measuring the donor's moving foot targets."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from port_overhead import protected_signature

source = HERE.parent / 'foot_attacks_r27/audit_motion.py'
code = source.read_text()
edits = {
    "    body, helmet, board =":
        "    reference = json.loads(Path(build['donor_reference']).read_text())\n"
        "    assert sha(Path(build['donor_reference'])) == build['donor_reference_sha256']\n"
        "    source_rows = reference['rows']\n"
        "    def expected_foot(phase, side):\n"
        "        x = min(192., max(0., (phase-build['start'])/(build.get('donor_end',build['end'])-build['start'])*192))\n"
        "        a,b=source_rows[math.floor(x)],source_rows[math.ceil(x)]\n"
        "        bone='foot_'+('r' if side=='Right' else 'l')\n"
        "        target=Matrix(a['bones'][bone]).translation.lerp(Matrix(b['bones'][bone]).translation,x%1)\n"
        "        return planted[side]+(target-Matrix(source_rows[0]['bones'][bone]).translation)*build['leg_ratio']\n"
        "    body, helmet, board =",
    " - planted[side]).length)": " - expected_foot(phase, side)).length)",
    "    original = compact_assets()": "    original = protected_signature(rig)",
    "build['source_asset_hashes'].items()": "build['protected_signature'].items()",
    "maximum_planted_ankle_error=maximum_ankle": "maximum_donor_ankle_target_error=maximum_ankle",
    "    frame(build['start'])\n    guard = Guard(rig)":
        "    frame(build['start'])\n    guard = Guard(rig)",
}
for before, after in edits.items():
    assert code.count(before) == 1, (before, code.count(before))
    code = code.replace(before, after)
namespace = dict(__name__='r28_equipped_audit', __file__=str(source), protected_signature=protected_signature)
exec(compile(code, str(source), 'exec'), namespace)
namespace['main']()
