import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loom.security import get_master_token

_token = get_master_token()
dl_cmd = f'Invoke-WebRequest -Uri "http://192.168.99.1:5555/api/storage/file/laptop_openclaw.json" -Headers @{{"X-Fabric-Token"="{_token}"}} -OutFile "C:\\Users\\natsa\\.openclaw\\openclaw.json"'

payload = {
    "command": dl_cmd,
    "target_node": "local",
    "require_approval": False,
    "timeout_sec": 15
}

req = urllib.request.Request(
    "http://192.168.99.2:5555/api/admin/exec",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json", "X-Fabric-Token": _token}
)

try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        print("Laptop Sync Result:", resp.read().decode())
except Exception as e:
    print("Error:", e)
