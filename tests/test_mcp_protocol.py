import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class MCPTests(unittest.TestCase):
    def test_initialize_tools_and_status(self):
        with tempfile.TemporaryDirectory() as td:
            env=os.environ.copy(); env["ACWB_VAULT"]=str(Path(td)/"vault")
            payload="\n".join([
                json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}),
                json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}),
                json.dumps({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"vault_status","arguments":{}}}), ""
            ])
            p=subprocess.run([sys.executable,str(ROOT/"mcp_server.py")],input=payload,text=True,capture_output=True,env=env,check=True)
            lines=[json.loads(x) for x in p.stdout.splitlines()]
            self.assertEqual(lines[0]["result"]["serverInfo"]["version"],"1.3.0")
            self.assertGreaterEqual(len(lines[1]["result"]["tools"]),14)
            self.assertIn("disk_free_bytes",lines[2]["result"]["content"][0]["text"])

if __name__ == "__main__": unittest.main()
