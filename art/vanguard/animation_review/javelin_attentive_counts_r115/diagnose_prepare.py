"""Bounded reproduction of the refused tracking-row template; no mutation."""
import ast
import json
import locale
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
recipe = (HERE / 'prepare_failed_encoding.py').read_text(encoding='utf-8')
tree = ast.parse(recipe)
expected = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'old' for t in n.targets))
source = (HERE.parent / 'javelin_idle_counts_r114/record.py').read_text(encoding='utf-8') if '--utf8' in sys.argv else (HERE.parent / 'javelin_idle_counts_r114/record.py').read_text()
text = source.replace('R114', 'R115').replace('r114', 'r115').replace('relaxed', 'attentive').replace('Relaxed', 'Attentive')
actual = next(r for r in text.splitlines() if r.startswith("new = '| Alert/attentive"))
diff = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b), None)
print(json.dumps({'preferred_encoding': locale.getpreferredencoding(False), 'matches': actual == expected, 'difference_at': diff, 'actual_excerpt': actual[max(0, (diff or 0) - 25):(diff or 0) + 70], 'expected_excerpt': expected[max(0, (diff or 0) - 25):(diff or 0) + 70]}, ensure_ascii=True))
assert (actual == expected) == ('--utf8' in sys.argv)
