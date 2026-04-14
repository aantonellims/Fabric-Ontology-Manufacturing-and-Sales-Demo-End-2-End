"""Delete the corrupted V2 ontology and clear config."""
import json
import urllib.request
import urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}"}

print(f"Deleting V2 ontology: {ont_v2_id}")
url = f"{API}/workspaces/{ws_id}/items/{ont_v2_id}"
req = urllib.request.Request(url, headers=h, method="DELETE")
try:
    resp = urllib.request.urlopen(req)
    print(f"Deleted: HTTP {resp.status}")
except urllib.error.HTTPError as exc:
    err = exc.read().decode() if exc.fp else ""
    print(f"HTTP {exc.code}: {err[:300]}")

# Clear config
config["ontologyV2"]["id"] = None
with open("ontologies/SaintGobain/config.json", "w") as f:
    json.dump(config, f, indent=4)
print("Cleared ontologyV2.id in config.json")
