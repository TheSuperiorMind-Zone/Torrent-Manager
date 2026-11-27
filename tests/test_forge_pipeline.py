import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import make_forge
from tools.forge_pipeline import assemble, parse_forge


class ForgePipelineTests(unittest.TestCase):
    def test_parse_v27_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            archive = make_forge(Path(td) / "sample.forge")
            report = parse_forge(archive)
            self.assertEqual(report["version"], 27)
            self.assertEqual(report["entries_total"], 2)
            self.assertEqual(report["filesets"], 1)
            self.assertEqual(report["entries"][0]["name"], "test/one.bin")
            self.assertEqual(report["entries"][0]["size"], 5)
            self.assertEqual(report["entries"][1]["name"], "test/two.bin")

    def test_filter_names(self):
        with tempfile.TemporaryDirectory() as td:
            archive = make_forge(Path(td) / "sample.forge")
            report = parse_forge(archive, "TWO")
            self.assertEqual(report["entries_total"], 2)
            self.assertEqual(report["entries_matched"], 1)
            self.assertEqual(report["entries"][0]["name"], "test/two.bin")

    def test_assemble_verifies_chunk_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            staging.mkdir()
            output = root / "output"
            source = b"first chunk/" + b"second chunk"
            chunk = staging / "incoming" / "batch" / "part-000.bin"
            chunk.parent.mkdir(parents=True)
            chunk.write_bytes(source)
            manifest = {
                "format": "ACR_FORGE_CHUNKS_V1",
                "files": [{
                    "name": "notes.bin",
                    "size": len(source),
                    "chunks": [{
                        "path": "incoming/batch/part-000.bin",
                        "size": len(source),
                        "sha256": hashlib.sha256(source).hexdigest(),
                    }],
                }],
            }
            manifest_path = staging / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            assembled = assemble(manifest_path, staging, output)
            self.assertEqual(len(assembled), 1)
            self.assertEqual(assembled[0].read_bytes(), source)

    def test_assemble_rejects_bad_chunk_hash(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            staging.mkdir()
            chunk = staging / "part.bin"
            chunk.write_bytes(b"payload")
            manifest = {
                "format": "ACR_FORGE_CHUNKS_V1",
                "files": [{
                    "name": "x.bin",
                    "size": 7,
                    "chunks": [{
                        "path": "part.bin",
                        "size": 7,
                        "sha256": "0" * 64,
                    }],
                }],
            }
            manifest_path = staging / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                assemble(manifest_path, staging, root / "out")


if __name__ == "__main__":
    unittest.main()
