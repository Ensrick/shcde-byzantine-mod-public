"""Reproduce the row mismatch, preserve failed source, preflight before writes."""
import hashlib
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
AR = HERE.parent
p = AR / 'javelin_walk_counts_r116/approve.py'
s = p.read_text(encoding='utf-8')
assert 'Reduced-count walks (R116)' in s
(HERE / 'approve_walk_failed.py').write_text(s, encoding='utf-8')
rows = (AR.parent / 'APPROVALS.md').read_text(encoding='utf-8', errors='surrogateescape').splitlines()
red = [r for r in rows if r.startswith('| Reduced-count walks (R116) |')]
green = [r for r in rows if r.startswith('| Reduced-count walk (R116) |')]
assert not red and len(green) == 1
d = {'failed_source_sha256': hashlib.sha256(s.encode()).hexdigest(), 'failed_row_match_count': len(red), 'corrected_row_match_count': len(green), 'scope': 'Offline approval row template; no scene, rendering, native export or installation touched.'}
(HERE / 'approval_template_checks.json').write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
s = s.replace('Reduced-count walks (R116)', 'Reduced-count walk (R116)')
preflight = """# Validate the exact destination row before any metadata mutation.
approval_rows = (AR.parent / 'APPROVALS.md').read_text(encoding='utf-8', errors='surrogateescape').splitlines()
assert len([r for r in approval_rows if r.startswith('| Reduced-count walk (R116) |')]) == 1
"""
assert s.count('receipt = {') == 1
s = s.replace('receipt = {', preflight + 'receipt = {')
p.write_text(s, encoding='utf-8')
p = HERE / 'prepare.py'
s = p.read_text(encoding='utf-8')
needle = "s = s.replace('Ok next', 'Good, next?')"
assert s.count(needle) == 1
s = s.replace(needle, "s = s.replace('Reduced-count walks', 'Reduced-count walk')\n" + needle)
p.write_text(s, encoding='utf-8')
print('RED zero plural-row matches; GREEN exact singular row found. Preflight added; original failed source retained.')
