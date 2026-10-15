"""Record this reviewed source using the scoped ledger/private-index procedure."""
from pathlib import Path
H = Path(__file__).resolve().parent
source = H.parent / 'shoulder_follow/record.py'
code = source.read_text(encoding='utf8')
start = code.index('note=(')
end = code.index('\ndata=read(', start)
note = (' 2026-10-14 R115 downward source current-fitting B1480270f proposed for author review. '
        'Actual original R108-forward/R105C-downward armor coordinates, UV/topology, rest/bind and deform weights match exactly; approved C source-local cuff/27-vertex shoulder deltas transferred only after that proof. '
        'Original fists/actions/rig/horse/cape/plume/recovery retained; approved helmet material and4mm clasp fitted to actual downward armor using49 anchors. '
        'Fresh201-half-phase wrist/collar checks and401-quarter-phase saved contacts plus complete three-view native-time material review in art/cataphract/production/r115/downward_current. '
        'Failed A13-pair contact result, exact source/logs and actual RED reproducer retained; B measured constant2mm seating allowance passes same full saved gate. '
        'Private native/media backup readback verified. Author current-downward verdict and remaining source/export/routing/first one-appearance/both-weapons test pending; game unchanged.')
code = code[:start] + 'note=' + repr(note) + '\n' + code[end:]
old = 'art(cataphract): correct hip-bound shoulder trim on forward thrust'
assert code.count(old) == 1
code = code.replace(old, 'art(cataphract): carry approved fitting through downward lance source')
old = 'Preserve exact original hands, motion and native physics. Retain rejected trials.'
assert code.count(old) == 1
code = code.replace(old, 'Exact source-bind compatibility checked before local fitting transfer. Preserve original hands, full native attack/recovery and physics.')
old = '2026-10-14 Codex Cataphract shoulder source correction:'
assert code.count(old) == 1
code = code.replace(old, '2026-10-14 Codex RELEASE R115 downward-source fitting:')
exec(compile(code, str(source), 'exec'), {'__file__': str(H/'record.py'), '__name__':'__main__'})
