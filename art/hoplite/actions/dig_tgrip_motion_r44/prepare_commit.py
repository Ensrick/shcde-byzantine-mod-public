"""Adapt the tested private-index row-owned commit helper, never broad staging."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H.parent/'dig_dgrip_reset_r43/commit_review.py').read_text(encoding='utf-8')
s=s.replace('R43','R44').replace('r43','r44')
s=s.replace("b'2026-10-09 Hoplite fresh shovel reset (author direction'","b'2026-10-09 Hoplite R44 animation direction:'")
s=s.replace("('fresh_end_grip_aj.blend',)","('level_start.blend','hoplite_tgrip_motion.blend','hoplite_tgrip_motion_a.blend')")
s=s.replace('Reset Hoplite digging with new shovel and marked-reference static review','Animate Hoplite shovel stroke with level T grip and guarded exact recovery')
s=s.replace('Hoplite R44 static reference review','Hoplite R44 native motion review')
s=s.replace('assert len(paths) < 500','assert len(paths) < 600')
s=s.replace("git('add', '-f', '--', *paths, env=env)","git('add', '-f', '--pathspec-from-file=-', '--pathspec-file-nul', data=b'\\0'.join(p.encode() for p in paths)+b'\\0', env=env)")
s=s.replace("editable = [p for p in paths if not p.endswith('.log')", "editable = [p for p in paths if Path(p).suffix in ('.py','.json','.md','.txt')")
s=s.replace("    for path in paths:\n        line = git('ls-tree', committed, '--', path).split(b'\\t', 1)[0].split()\n        update += line[0] + b' ' + line[2] + b'\\t' + path.encode() + b'\\n'", "    owned_tree = {r.split(b'\\t',1)[1]:r.split(b'\\t',1)[0].split() for r in git('ls-tree','-r','-z',committed,'--',H.relative_to(ROOT).as_posix()).split(b'\\0') if r}\n    for path in paths:\n        line = owned_tree[path.encode()]\n        update += line[0] + b' ' + line[2] + b'\\t' + path.encode() + b'\\n'")
(H/'commit_review.py').write_text(s,encoding='utf-8')
