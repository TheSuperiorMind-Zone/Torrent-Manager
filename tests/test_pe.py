import tempfile, unittest
from pathlib import Path
from acwb_lib.pe import inspect_pe, patch_pe
from tests.helpers import make_pe

class PETests(unittest.TestCase):
    def test_pe_inspection_and_patch(self):
        with tempfile.TemporaryDirectory() as td:
            p = make_pe(Path(td)/"ACC.exe"); info = inspect_pe(p)
            self.assertEqual(info["format"], "PE32+"); self.assertEqual(info["sections"][0]["name"], ".text")
            backup = Path(td)/"ACC.exe.bak"
            patch_pe(p, 0x210, b"ABCD", b"WXYZ", backup)
            self.assertEqual(p.read_bytes()[0x210:0x214], b"WXYZ")
            self.assertEqual(backup.read_bytes()[0x210:0x214], b"ABCD")

if __name__ == "__main__": unittest.main()
