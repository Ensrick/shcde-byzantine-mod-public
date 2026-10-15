from pathlib import Path
path = Path(__file__).resolve().parents[4] / 'art/varangian/review_tools/axe_weighted_death_r1/record_board.py'
exec(compile(path.read_text(), str(path), 'exec'))
