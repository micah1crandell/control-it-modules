import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('module_contract', Path(__file__).resolve().parents[1] / 'module_contract.py')
contract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(contract)

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'test_module.json'
        self.node = shutil.which('node')
        if not self.node: self.skipTest('node is required')
        self.data = {'id': 'test_module', 'name': 'Test', 'version': '1.0.0', 'actions': [], 'driverScript': 'while (true) {}'}

    def check(self):
        self.path.write_text(json.dumps(self.data), encoding='utf-8')
        contract.check(self.path, self.node)

    def test_syntax_only_does_not_execute(self):
        self.check()

    def test_rejects_future_contract(self):
        self.data['validationContractVersion'] = 2
        with self.assertRaisesRegex(ValueError, 'unsupported validationContractVersion'): self.check()

    def test_rejects_duplicate_action_and_invalid_fields(self):
        self.data['actions'] = [{'id':'go'}, {'id':'go'}]
        with self.assertRaisesRegex(ValueError, 'duplicate action'): self.check()
        self.data['actions'] = [{'id':'go', 'inputs':[{'id':'x','type':'number','minValue':3,'maxValue':1}]}]
        with self.assertRaisesRegex(ValueError, 'minimum'): self.check()

    def test_rejects_bad_script_and_transport(self):
        self.data['driverScript'] = 'module.exports = {'
        with self.assertRaisesRegex(ValueError, 'syntax'): self.check()
        self.data['driverScript'] = ''
        self.data['connectionConfig'] = {'transport':'invalid'}
        with self.assertRaisesRegex(ValueError, 'transport'): self.check()

if __name__ == '__main__': unittest.main()
