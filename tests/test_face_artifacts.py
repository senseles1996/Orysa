"""Verify shipped bytes without instantiating third-party code."""
import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class FaceArtifactsTest(unittest.TestCase):
    def test_reviewed_sources(self):
        manifest = json.loads((ROOT / 'docs/face-landmarker/sbom.cdx.json').read_text())
        sdk, model = manifest['components']
        self.assertEqual(sdk['version'], '1.4.0')
        self.assertEqual(model['version'], 'cfb66f449dc5cb9f8dada3d52174d4cdae1c9ef1')
        self.assertEqual(model['hashes'][0]['content'],
                         '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff')
        worker = (ROOT / 'static/face-worker.js').read_text()
        files = [f for f in sdk['components'] if f['type'] == 'file']
        self.assertEqual(len(files), 5)
        for item in files + [model]:
            actual = hashlib.sha256((ROOT / item['name']).read_bytes()).hexdigest()
            self.assertEqual(actual, item['hashes'][0]['content'], item['name'])
            if item['name'].startswith('static/'):
                self.assertIn(actual, worker)
        with zipfile.ZipFile(ROOT / model['name']) as task:
            self.assertCountEqual(task.namelist(), [f['name'] for f in model['components']])
            for f in model['components']:
                self.assertEqual(hashlib.sha256(task.read(f['name'])).hexdigest(),
                                 f['hashes'][0]['content'])
