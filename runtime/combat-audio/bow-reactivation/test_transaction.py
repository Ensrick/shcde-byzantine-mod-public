"""Real bow-only file/config operations in disposable fixtures; no game writes."""
import importlib.util, tempfile, unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('bow_transaction', Path(__file__).with_name('transaction.py'))
tool = importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)

class FileChecks(unittest.TestCase):
    def test_config_only_changes_bow(self):
        raw = b'# untouched\r\nBowCustomRotation = false\r\nSwordImpactCustomPercent = 0\r\nNonfatalMeleeHurtPercent = 10\r\n'
        self.assertEqual(tool.config_bytes(raw), raw.replace(b'BowCustomRotation = false', b'BowCustomRotation = true'))
        for invalid in [raw.replace(b'Percent = 0', b'Percent = 50'), raw.replace(b'Percent = 10', b'Percent = 100'), raw.replace(b'false', b'true')]:
            with self.assertRaises(RuntimeError): tool.config_bytes(invalid)

    def test_two_file_transaction_success_and_partial_failure(self):
        for fail in [False, True]:
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder); game = root / 'game'; game.mkdir(); backup = root / 'backup'
                config = tool.within(game, tool.CONFIG); config.parent.mkdir(parents=True); config.write_bytes(b'old config')
                before = tool.within(backup, 'before/' + tool.CONFIG); before.parent.mkdir(parents=True); before.write_bytes(b'old config')
                cfg = root / 'new.cfg'; cfg.write_bytes(b'new config'); bank = root / 'bank.dat'; bank.write_bytes(b'bank')
                candidates = {tool.CONFIG: cfg, tool.BANK: bank}
                def copy(source, target):
                    target.write_bytes(source.read_bytes())
                    if fail and str(target).endswith('BowShots.dat'): raise OSError('injected after partial write')
                if fail:
                    with self.assertRaises(OSError): tool.apply_files(game, candidates, backup, {tool.CONFIG: 'old', tool.BANK: None}, lambda: None, copy)
                    self.assertEqual(config.read_bytes(), b'old config')
                    self.assertFalse(tool.within(game, tool.BANK).exists())
                    self.assertEqual(tool.within(backup, 'failed/' + tool.BANK).read_bytes(), b'bank')
                else:
                    tool.apply_files(game, candidates, backup, {tool.CONFIG: 'old', tool.BANK: None}, lambda: None, copy)
                    self.assertEqual(config.read_bytes(), b'new config')
                    self.assertEqual(tool.within(game, tool.BANK).read_bytes(), b'bank')

    def test_failed_validation_restores_both_targets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); game = root / 'game'; game.mkdir(); backup = root / 'backup'
            config = tool.within(game, tool.CONFIG); config.parent.mkdir(parents=True); config.write_bytes(b'old')
            before = tool.within(backup, 'before/' + tool.CONFIG); before.parent.mkdir(parents=True); before.write_bytes(b'old')
            cfg = root / 'new.cfg'; cfg.write_bytes(b'new'); bank = root / 'bank.dat'; bank.write_bytes(b'bank')
            def reject(): raise RuntimeError('injected ABI/receipt gate failure')
            with self.assertRaises(RuntimeError): tool.apply_files(game, {tool.CONFIG: cfg, tool.BANK: bank}, backup, {tool.CONFIG: 'old', tool.BANK: None}, reject)
            self.assertEqual(config.read_bytes(), b'old'); self.assertFalse(tool.within(game, tool.BANK).exists())

    def test_traversal_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError): tool.within(Path(folder), '../foreign')

if __name__ == '__main__': unittest.main()
