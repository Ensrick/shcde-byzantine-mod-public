"""Exercise the actual source-sheet clipping gate against retained RED and corrected views."""
import argparse
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--font', type=Path, required=True)
    args = parser.parse_args()
    trial = Path(tempfile.mkdtemp(prefix='catalog-gate-', dir=args.scratch))
    results = []
    for label, directory, expected in [('clipped_RED', 'older_a', 1), ('corrected_GREEN', 'catalog_a', 0)]:
        job = trial / f'{label}.json'
        job.write_text(json.dumps(dict(title=label, items=[dict(id='H2', directory=str(args.scratch / directory), label='Round shield')])))
        process = subprocess.run([sys.executable, str(HERE / 'compose.py'), '--jobs', str(job), '--out', str(trial / f'{label}.png'),
                                  '--font', str(args.font)], capture_output=True, text=True)
        assert process.returncode == expected, (label, process.stdout, process.stderr)
        if expected:
            assert 'AssertionError' in process.stderr and 'H2_front.png' in process.stderr
        results.append(dict(test=label, exit_code=process.returncode, expected=expected))
    spec = importlib.util.spec_from_file_location('catalog_safe_extract', HERE.parent / 'sword_options_r1/extract.py')
    extractor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(extractor)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, 'w') as file:
        file.writestr('../outside.obj', 'v 0 0 0\n')
    archive.seek(0)
    try:
        extractor.unpack(archive, trial / 'traversal')
        raise AssertionError('Traversal accepted')
    except ValueError as error:
        assert 'Unsafe archive member' in str(error)
    assert not (trial / 'outside.obj').exists()
    results.append(dict(test='ZIP traversal rejected before outside write', passed=True))
    (trial / 'checks.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results))


if __name__ == '__main__':
    main()
