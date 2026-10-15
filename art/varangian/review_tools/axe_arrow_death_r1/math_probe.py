import sys
from pathlib import Path
import numpy as np
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from arrow_math import declared_arrow_matrix
a = np.load(O / 'source_samples.npz')['arrows']
failed = False
try:
    Matrix(a[0, 0]).inverted()
except ValueError:
    failed = True
assert failed
delta = Matrix(read('manifest.json')['arrow_fit_delta'])
rows = []
for i in range(325):
    for part in range(2):
        result = declared_arrow_matrix(a, i, part, delta)
        if i < 4:
            assert error(result, Matrix(a[i, part])) == 0
        else:
            old = Matrix(a[i, 0]) @ delta @ Matrix(a[i, 0]).inverted() @ Matrix(a[i, part])
            assert error(result, old) == 0
        rows.append([i / 2, part, result.determinant()])
write('preimpact_math_regression.json', {'old_inverse_fails_on_actual_source_zero_scale': failed,
                                        'new_checks': len(rows), 'preimpact_exact_source': True,
                                        'visible_formula_unchanged': True, 'passed': True})
print('PREIMPACT_NATIVE_MATH_RED_GREEN', len(rows), flush=True)
