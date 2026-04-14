"""Deploy V2 ontology with verbose error logging."""
import json
import base64
import time
import urllib.request
import urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API_BASE = "https://api.fabric.microsoft.com/v1"
CONFIG_PATH = Path("ontologies/SaintGobain/config.json")
ONTOLOGY_V2_PATH = Path("ontologies/SaintGobain/ontology-v2")

def get_token():
    return DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token

def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()

def inject_runtime_values(text, config):
    text = text.replace("__WORKSPACE_ID__", config["workspace"]["id"])
    text = text.replace("__LAKEHOUSE_ID__", config["lakehouse"]["id"])
    text = text.replace("__EVENTHOUSE_ID__", config["eventhouse"]["id"])
    text = text.replace("__KQL_QUERY_URI__", config["kqlDatabase"]["queryServiceUri"])
    text = text.replace("__KQL_DB_NAME__", config["kqlDatabase"]["name"])
    return text

def load_json_dir(directory, config):
    results = []
    if not directory.exists():
        return results
    for f in sorted(directory.glob("*.json")):
        raw = inject_runtime_values(f.read_text(encoding="utf-8"), config)
        results.append(json.loads(raw))
    return results

with open(CONFIG_PATH) as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
token = get_token()
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

if not ont_v2_id:
    print("ontologyV2.id is null — need to create first")
    exit(1)

print(f"V2 ontology: {ont_v2_id}")

# Build parts (same logic as deploy_ontology_v2.py)
parts = []
ont_name = config["ontologyV2"]["name"]
platform = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Ontology", "displayName": ont_name},
    "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
}
parts.append({"path": ".platform", "payload": b64(platform), "payloadType": "InlineBase64"})
parts.append({"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"})

entity_types = load_json_dir(ONTOLOGY_V2_PATH / "entity-types", config)
nts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "nontimeseries", config)
ts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "timeseries", config)

all_bindings = {}
for binding in nts_bindings + ts_bindings:
    et_id = binding.get("entityTypeId", "unknown")
    all_bindings.setdefault(et_id, []).append(binding)

for et in entity_types:
    et_id = et["id"]
    parts.append({"path": f"EntityTypes/{et_id}/definition.json", "payload": b64(et), "payloadType": "InlineBase64"})
    for binding in all_bindings.get(et_id, []):
        binding_id = binding["id"]
        binding_payload = {k: v for k, v in binding.items() if k != "entityTypeId"}
        parts.append({"path": f"EntityTypes/{et_id}/DataBindings/{binding_id}.json", "payload": b64(binding_payload), "payloadType": "InlineBase64"})

relationships = load_json_dir(ONTOLOGY_V2_PATH / "relationships", config)
for rel in relationships:
    rel_id = rel["id"]
    parts.append({"path": f"RelationshipTypes/{rel_id}/definition.json", "payload": b64(rel), "payloadType": "InlineBase64"})

contextualizations = load_json_dir(ONTOLOGY_V2_PATH / "contextualizations", config)
for ctx in contextualizations:
    rel_id = ctx.get("relationshipTypeId", "unknown")
    ctx_id = ctx["id"]
    ctx_payload = {k: v for k, v in ctx.items() if k != "relationshipTypeId"}
    parts.append({"path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx_id}.json", "payload": b64(ctx_payload), "payloadType": "InlineBase64"})

print(f"Parts: {len(parts)}")
for p in parts:
    print(f"  {p['path']}")

# Push with VERBOSE error capture
url = f"{API_BASE}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition"
data = json.dumps({"definition": {"parts": parts}}).encode()
req = urllib.request.Request(url, data=data, headers=h, method="POST")

try:
    resp = urllib.request.urlopen(req)
    raw = resp.read()
    loc = resp.headers.get("Location", "")
    ra = int(resp.headers.get("Retry-After", "10"))
    print(f"POST: HTTP {resp.status}, Location={loc[:100]}")
except urllib.error.HTTPError as exc:
    raw = exc.read().decode() if exc.fp else ""
    loc = exc.headers.get("Location", "")
    ra = int(exc.headers.get("Retry-After", "10"))
    print(f"POST: HTTP {exc.code}, Location={loc[:100]}")
    if exc.code not in (202,):
        print(f"Error body: {raw[:500]}")
        exit(1)

if loc:
    time.sleep(ra)
    for i in range(30):
        poll_req = urllib.request.Request(loc, headers=h)
        op = json.loads(urllib.request.urlopen(poll_req).read())
        status = op.get("status", "")
        print(f"[{i}] Status: {status}")
        if status == "Succeeded":
            print("SUCCESS!")
            break
        if status == "Failed":
            print(f"FAILED — full error:")
            print(json.dumps(op, indent=2))
            # Also try /result endpoint
            try:
                result_req = urllib.request.Request(loc + "/result", headers=h)
                result = json.loads(urllib.request.urlopen(result_req).read())
                print(f"\nResult endpoint:")
                print(json.dumps(result, indent=2)[:2000])
            except Exception as e:
                print(f"No result endpoint: {e}")
            break
        time.sleep(5)
