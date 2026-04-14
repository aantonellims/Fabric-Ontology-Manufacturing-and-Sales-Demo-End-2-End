"""Binary search which entity type breaks the V2 ontology deploy."""
import json, base64, time, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
ont_name = config["ontologyV2"]["name"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()

def inject(text):
    return text.replace("__WORKSPACE_ID__", config["workspace"]["id"]).replace("__LAKEHOUSE_ID__", config["lakehouse"]["id"]).replace("__EVENTHOUSE_ID__", config["eventhouse"]["id"]).replace("__KQL_QUERY_URI__", config["kqlDatabase"]["queryServiceUri"]).replace("__KQL_DB_NAME__", config["kqlDatabase"]["name"])

def lro(url, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "5"))
    except urllib.error.HTTPError as exc:
        loc = exc.headers.get("Location", "")
        ra = int(exc.headers.get("Retry-After", "5"))
        if exc.code != 202:
            return {"status": "Failed", "error": f"HTTP {exc.code}"}
    if loc:
        time.sleep(ra)
        for _ in range(30):
            op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
            if op.get("status") in ("Succeeded", "Failed"):
                return op
            time.sleep(5)
    return {"status": "unknown"}

ET_PATH = Path("ontologies/SaintGobain/ontology-v2/entity-types")

# Load all entity files
et_files = sorted(ET_PATH.glob("*.json"))
print(f"Entity type files ({len(et_files)}):")
for f in et_files:
    et = json.loads(inject(f.read_text()))
    print(f"  {f.name:30s} id={et['id']} name={et['name']}")

base_parts = [
    {"path": ".platform", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Ontology", "displayName": ont_name},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
    }), "payloadType": "InlineBase64"},
    {"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"},
]

# Test each entity individually  
print("\n=== Testing each entity individually ===")
for f in et_files:
    et = json.loads(inject(f.read_text()))
    parts = list(base_parts) + [
        {"path": f"EntityTypes/{et['id']}/definition.json", "payload": b64(et), "payloadType": "InlineBase64"}
    ]
    result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
    status = result.get("status", "?")
    mark = "✓" if status == "Succeeded" else "✗"
    print(f"  {mark} {f.name:30s} → {status}")

# Test adding one at a time to find the conflict  
print("\n=== Cumulative add (find conflict pair) ===")
cumulative_parts = list(base_parts)
for f in et_files:
    et = json.loads(inject(f.read_text()))
    cumulative_parts.append(
        {"path": f"EntityTypes/{et['id']}/definition.json", "payload": b64(et), "payloadType": "InlineBase64"}
    )
    result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": cumulative_parts}})
    status = result.get("status", "?")
    n = len(cumulative_parts) - 2
    mark = "✓" if status == "Succeeded" else "✗"
    print(f"  {mark} +{f.name:30s} ({n} entities total) → {status}")
    if status != "Succeeded":
        print(f"    CONFLICT: adding {f.name} broke it!")
        print(f"    Entity: {json.dumps(et, indent=2)[:500]}")
        break
