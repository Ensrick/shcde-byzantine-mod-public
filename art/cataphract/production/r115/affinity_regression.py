"""Actual rejected guard AST RED and corrected native worker readback GREEN."""
from pathlib import Path
import ast, ctypes, hashlib, json, os
H = Path(__file__).resolve().parent
failed = H / '_work/failures/finish_affinity_A/finish_rest.py'
source = failed.read_text(encoding='utf8')
node = next(x for x in ast.parse(source).body if isinstance(x, ast.If))
result = {'failed_commit': 'e59c4fcd54', 'original_script_sha256': hashlib.sha256(failed.read_bytes()).hexdigest()}
try:
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(failed), 'exec'), {'ctypes': ctypes, 'os': os})
except AssertionError:
    result['original_guard'] = 'RED'; result['original_native_error'] = ctypes.windll.kernel32.GetLastError()
else:
    raise AssertionError('Failed original production guard did not reproduce')
from cpu_guard import bound_current_process
result['corrected_guard'] = bound_current_process()
assert result['corrected_guard']['logical_cpus'] == 1 and result['corrected_guard']['native_readback']
result['corrected_result'] = 'GREEN'
(H / 'affinity_regression.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
print('Original committed guard RED, Windows error', result['original_native_error'], '; typed native readback GREEN')
