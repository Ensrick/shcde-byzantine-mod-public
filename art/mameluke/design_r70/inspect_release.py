"""Causal inspection of held keys and expanded collider overlap; no repair."""
from pathlib import Path
H=Path(__file__).resolve().parent
p=H/'simulate_props.py'
exec(compile(p.read_text().split('world=s.rigidbody_world;world.substeps_per_frame=40')[0],str(p),'exec'))
rows=[]
for f in range(1,16):
    frame(f)
    row={'frame':f}
    for key,ob in [('shield',proxy),('sabre',weapon)]:
        row[key]={'source_position':list(tracks[key][f-1].translation),'physics_key_position':list(ob.matrix_world.translation),'quaternion':list(ob.rotation_quaternion)}
    rows.append(row)
(H/'release_inspection.json').write_text(json.dumps({'held_keys':rows,'shield_initial_visible_vertices':len(board),'handle_cells':len(groups),'note':'Physics world disabled; inspect key continuity independently'},indent=2))
print('## held-key continuity',json.dumps(rows),flush=True)
