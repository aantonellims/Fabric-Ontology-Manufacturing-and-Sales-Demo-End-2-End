"""Quick check: list all items in the workspace."""
import json, urllib.request
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}"}

req = urllib.request.Request(f"{API}/workspaces/{ws_id}/items", headers=h)
resp = json.loads(urllib.request.urlopen(req).read())
for item in resp.get("value", []):
    itype = item.get("type", "?")
    name = item.get("displayName", "?")
    iid = item.get("id", "?")
    print(f"  {itype:25s} {name:45s} {iid}")
