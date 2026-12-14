import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPOSITORY = Path(__file__).resolve().parents[2]
VALIDATOR = REPOSITORY / 'scripts/validate.py'
if not VALIDATOR.exists():
    VALIDATOR = REPOSITORY / 'Control It/CommunityModules/scripts/validate.py'

class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        raw = json.dumps({'id':'example', 'name':'Example', 'version':'1.0.0', 'manufacturer':'Test', 'actions':[]}).encode()
        (self.root/'example.json').write_bytes(raw)
        self.entry = {'id':'example', 'version':'1.0.0', 'sha256':hashlib.sha256(raw).hexdigest()}

    def run_validator(self, entries):
        (self.root/'manifest.json').write_text(json.dumps({'modules':entries}), encoding='utf-8')
        return subprocess.run([sys.executable, str(VALIDATOR), str(self.root)], capture_output=True, text=True)

    def test_accepts_matching_inventory(self):
        self.assertEqual(self.run_validator([self.entry]).returncode, 0)

    def test_rejects_duplicate_and_missing_entries(self):
        self.assertNotEqual(self.run_validator([self.entry,self.entry]).returncode, 0)
        self.assertNotEqual(self.run_validator([self.entry, {'id':'missing'}]).returncode, 0)

    def test_rejects_manifest_version_mismatch(self):
        self.assertNotEqual(self.run_validator([{**self.entry,'version':'2.0.0'}]).returncode, 0)

if __name__ == '__main__': unittest.main()
