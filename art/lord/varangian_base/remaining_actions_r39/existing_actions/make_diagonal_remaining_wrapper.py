"""New immutable remaining-only wrapper; preserves the stopped V5 dispatch."""
from pathlib import Path

own = Path(__file__).resolve().parent
parent = own / 'run_diagonal_targets_v5.py'
text = parent.read_text()
text = text.replace('diagonal_targets_v5.log', 'diagonal_targets_v5_remaining.log')
text = text.replace("directory = WORK / 'existing_actions/diagonal_source_world_targets_v5'",
                    "directory = WORK / 'existing_actions/diagonal_source_world_targets_v5_remaining'")
text = text.replace('prepare_diagonal_targets_v5.py', 'check_diagonal_targets_remaining.py')
text = text.replace("OWN / 'arm_model.py',",
                    "OWN / 'arm_model.py', WORK / 'existing_actions/diagonal_source_world_targets_v5/TARGETS.json', WORK / 'existing_actions/diagonal_source_world_targets_v5/DESIRED_PHASES.jsonl',")
start = text.index('            targets_path = directory')
end = text.index('        except Exception', start)
text = text[:start] + '''            result_path = directory / 'RESULT.json'
            result = json.loads(result_path.read_text())
            assert result['samples'] == len(result['rows']) and (result['samples'] == 181 or result['bad_phases'])
            assert result['expected_samples'] == 181 and len(result['actual_equipment_names']) == 9
            state.update(status='COMPLETE desired observations; unsafe guide rejected' if result['bad_phases'] else 'COMPLETE full desired observations; protected arm solve/native pending', result=str(result_path), result_sha256=sha(result_path), bad_phases=result['bad_phases'])
''' + text[end:]
wrapper = own / 'run_diagonal_targets_remaining.py'
assert not wrapper.exists()
compile(text, str(wrapper), 'exec')
wrapper.write_text(text, encoding='utf-8')
print(wrapper, flush=True)
