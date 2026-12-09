"""Positive control for local spring-length changes in the installed Blender."""

import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial

source = HERE / 'rest_key_witness.py'
raw = source.read_bytes()
trial.require(hashlib.sha256(raw).hexdigest() == 'a41d8bbbe6c5877a3fa1229cc65e4183aea7a1da293e528b6d451d63f3b217b3',
              'Rest-key witness source changed')
template = raw.decode('utf-8').replace('\r\n', '\n')
for old, new in (
    ('lord-greeting-contact-20261209-rest-key-witness', 'lord-greeting-contact-20261209-spring-length-witness'),
    ('cloth_rest_key_witness_20261209', 'cloth_spring_length_witness_20261209'),
    ('greeting_cape_r43_rest_key_witness', 'greeting_cape_r43_spring_length_witness'),
    ("'native_worker.py', 'rest_key_witness.py'", "'native_worker.py', 'spring_length_witness.py'"),
    ("fast.HERE / 'rest_key_witness.py'", "fast.HERE / 'spring_length_witness.py'"),
    ('input_files={str(source): trial.sha(source)}', "input_files={str(source): trial.sha(source), str(HERE / 'rest_key_witness.py'): trial.sha(HERE / 'rest_key_witness.py')}"),
    ("            cloth.settings.rest_shape_key = rest\n"
     "            trial.require(cloth.settings.rest_shape_key == rest and not cloth.settings.use_dynamic_mesh,\n"
     "                          'Rest shape property did not take effect')",
     "            grow = obj.vertex_groups.new(name='Local growth')\n"
     "            grow.add([4, 5, 6, 7], 1., 'REPLACE')\n"
     "            cloth.settings.vertex_group_shrink = grow.name\n"
     "            cloth.settings.shrink_min = -.15\n"
     "            cloth.settings.shrink_max = 0.\n"
     "            trial.require(cloth.settings.vertex_group_shrink == grow.name\n"
     "                          and abs(cloth.settings.shrink_min + .15) < 1e-8\n"
     "                          and cloth.settings.shrink_max == 0., 'Wrong native local spring-length settings')"),
    ('max_pose_delta_m=float(differences.max()))',
     "max_pose_delta_m=float(differences.max()),\n"
     "                                       starting_surface_equal=np.array_equal(plain[0], rest[0]))\n"
     "        trial.require(np.array_equal(plain[0], rest[0]) and float(differences.max()) > .001,\n"
     "                      'Spring-length change failed to affect motion while preserving entry')"),
):
    template = trial.replace_once(template, old, new)
exec(compile(template, str(source), 'exec'))
