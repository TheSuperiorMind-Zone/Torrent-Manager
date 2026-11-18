import tempfile, unittest
from pathlib import Path
from acwb_lib.forge_v27 import ForgeV27, replace_entry
from tests.helpers import make_forge

class ForgeTests(unittest.TestCase):
    def test_parse_and_entry_names(self):
        with tempfile.TemporaryDirectory() as td:
            p = make_forge(Path(td)/"test.forge")
            with ForgeV27(p) as f:
                self.assertEqual(f.version, 27); self.assertEqual(len(f.entries), 2)
                self.assertEqual(f.read_entry(f.find("test/one.bin")), b"HELLO")

    def test_smaller_replacement(self):
        with tempfile.TemporaryDirectory() as td:
            p = make_forge(Path(td)/"test.forge")
            result = replace_entry(p, "test/one.bin", b"NEW", p)
            self.assertTrue(result["verified"])
            with ForgeV27(p) as f:
                self.assertEqual(f.find("test/one.bin")["size"], 3)
                self.assertEqual(f.read_entry(f.find("test/one.bin")), b"NEW")
                self.assertEqual(f.read_entry(f.find("test/two.bin")), b"DATA")

    def test_larger_replacement_appends_and_repoints(self):
        with tempfile.TemporaryDirectory() as td:
            p = make_forge(Path(td)/"test.forge"); old_size = p.stat().st_size
            payload = b"R" * 1000
            result = replace_entry(p, "test/one.bin", payload, p)
            self.assertTrue(result["verified"]); self.assertGreater(p.stat().st_size, old_size)
            self.assertEqual(result["new_offset"] % 0x8000, 0)
            with ForgeV27(p) as f:
                self.assertEqual(f.read_entry(f.find("test/one.bin")), payload)
                self.assertEqual(f.read_entry(f.find("test/two.bin")), b"DATA")

if __name__ == "__main__": unittest.main()
