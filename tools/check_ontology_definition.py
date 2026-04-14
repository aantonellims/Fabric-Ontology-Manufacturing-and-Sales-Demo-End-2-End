"""Check what the V2 ontology definition currently contains."""
import json, time, base64, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

url = f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/getDefinition"
req = urllib.request.Request(url, data=json.dumps({}).encode(), headers=h, method="POST")
try:
    resp = urllib.request.urlopen(req)
    loc = resp.headers.get("Location", "")
    ra = int(resp.headers.get("Retry-After", "5"))
except urllib.error.HTTPError as exc:
    loc = exc.headers.get("Location", "")
    ra = int(exc.headers.get("Retry-After", "5"))

time.sleep(ra)
for i in range(20):
    op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
    if op.get("status") == "Succeeded":
        try:
            result = json.loads(urllib.request.urlopen(
                urllib.request.Request(loc + "/result", headers=h)).read())
            parts = result.get("definition", {}).get("parts", [])
            print(f"Total parts: {len(parts)}")
            for p in parts:
                path = p.get("path", "")
                size = len(base64.b64decode(p.get("payload", "")))
                if "/definition.json" in path and "EntityTypes/" in path:
                    payload = json.loads(base64.b64decode(p["payload"]))
                    name = payload.get("name", "?")
                    ts = len(payload.get("timeseriesProperties", []))
                    props = len(payload.get("properties", []))
                    print(f"  ET: {name:20s} props={props} ts={ts}")
                elif "/definition.json" in path and "Relationship" in path:
                    payload = json.loads(base64.b64decode(p["payload"]))
                    print(f"  REL: {payload.get('name', '?')}")
                elif "DataBindings/" in path:
                    print(f"  BIND: {path}")
                elif "Contextualizations/" in path:
                    print(f"  CTX: {path}")
                else:
                    print(f"  {path} ({size}b)")
        except urllib.error.HTTPError:
            print("Result endpoint not available")
        break
    if op.get("status") == "Failed":
        print(f"getDefinition FAILED: {op.get('error', {})}")
        break
    time.sleep(5)
