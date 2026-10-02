"""Compose R40 without altering R39 review files."""
from pathlib import Path
import compose_melee_r39 as prior
prior.OUT=Path(__file__).resolve().parents[2]/'review/melee_free_reins_r40'
prior.main()
for p in prior.OUT.glob('*r39.*'):
    p.replace(p.with_name(p.name.replace('_r39','_r40')))
