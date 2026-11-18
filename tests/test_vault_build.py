import tempfile, unittest
from pathlib import Path
from acwb_lib.vault import Vault
from acwb_lib.build import assemble
from tests.helpers import make_pe, make_forge

class VaultBuildTests(unittest.TestCase):
    def test_import_backup_restore_and_build(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"vault"; src=Path(td)/"source"; src.mkdir()
            make_pe(src/"ACC.exe"); make_forge(src/"DataPC.forge"); make_forge(src/"DataPC_extra_chr.forge")
            v=Vault(root); v.create_project("ACR")
            v.import_file("ACR",src/"ACC.exe"); v.import_file("ACR",src/"DataPC.forge"); v.import_file("ACR",src/"DataPC_extra_chr.forge")
            work=v.work_file("ACR","ACC.exe"); original=work.read_bytes(); b=v.backup_file("ACR","ACC.exe")
            work.write_bytes(b"changed"); v.restore_backup("ACR",b["backup"],"ACC.exe")
            self.assertEqual(work.read_bytes(),original)
            result=assemble(v,"ACR","ACC.exe","DataPC.forge","DataPC_extra_chr.forge",Path(td)/"build")
            self.assertTrue(Path(result["zip"]).is_file()); self.assertEqual(len(result["manifest"]["files"]),3)

if __name__ == "__main__": unittest.main()
