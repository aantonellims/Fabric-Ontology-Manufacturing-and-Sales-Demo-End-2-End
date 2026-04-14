"""Minimal V2 ontology deploy — entities only, no bindings, to isolate the failure."""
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
    text = text.replace("__WORKSPACE_ID__", config["workspace"]["id"])
    text = text.replace("__LAKEHOUSE_ID__", config["lakehouse"]["id"])
    text = text.replace("__EVENTHOUSE_ID__", config["eventhouse"]["id"])
    text = text.replace("__KQL_QUERY_URI__", config["kqlDatabase"]["queryServiceUri"])
    text = text.replace("__KQL_DB_NAME__", config["kqlDatabase"]["name"])
    return text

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
            print(f"HTTP {exc.code}: {exc.read().decode()[:300] if exc.fp else ''}")
            return None
    if loc:
        time.sleep(ra)
        for i in range(30):
            op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
            s = op.get("status", "")
            if s == "Succeeded":
                return op
            if s == "Failed":
                print(f"FAILED: {json.dumps(op.get('error', {}), indent=2)}")
                return op
            time.sleep(5)
    return None

ET_PATH = Path("ontologies/SaintGobain/ontology-v2/entity-types")
REL_PATH = Path("ontologies/SaintGobain/ontology-v2/relationships")

# Test 1: Just platform + definition + 1 entity type
print("=== Test 1: Single entity (Plant) ===")
plant = json.loads(inject(open(ET_PATH / "plant.json").read()))
parts = [
    {"path": ".platform", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Ontology", "displayName": ont_name},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
    }), "payloadType": "InlineBase64"},
    {"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"},
    {"path": f"EntityTypes/{plant['id']}/definition.json", "payload": b64(plant), "payloadType": "InlineBase64"},
]
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"Result: {result.get('status') if result else 'None'}\n")

if not result or result.get("status") != "Succeeded":
    print("Single entity failed — fundamental issue")
    exit(1)

# Test 2: All entities (no bindings)
print("=== Test 2: All 11 entities (no bindings) ===")
parts2 = parts[:2]  # platform + definition
for f in sorted(ET_PATH.glob("*.json")):
    et = json.loads(inject(f.read_text()))
    parts2.append({"path": f"EntityTypes/{et['id']}/definition.json", "payload": b64(et), "payloadType": "InlineBase64"})
print(f"  {len(parts2)-2} entity types")
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts2}})
print(f"Result: {result.get('status') if result else 'None'}\n")

if not result or result.get("status") != "Succeeded":
    print("All entities failed — entity issue")
    exit(1)

# Test 3: Entities + relationships
print("=== Test 3: Entities + Relationships ===")
parts3 = list(parts2)
for f in sorted(REL_PATH.glob("*.json")):
    rel = json.loads(inject(f.read_text()))
    parts3.append({"path": f"RelationshipTypes/{rel['id']}/definition.json", "payload": b64(rel), "payloadType": "InlineBase64"})
print(f"  +{len(parts3)-len(parts2)} relationships")
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts3}})
print(f"Result: {result.get('status') if result else 'None'}\n")

if not result or result.get("status") != "Succeeded":
    print("Relationships failed")
    exit(1)

# Test 4: + Bindings
print("=== Test 4: + NTS Bindings ===")
parts4 = list(parts3)
NTS_PATH = Path("ontologies/SaintGobain/ontology-v2/bindings/nontimeseries")
for f in sorted(NTS_PATH.glob("*.json")):
    b = json.loads(inject(f.read_text()))
    et_id = b.pop("entityTypeId")
    bid = b["id"]
    parts4.append({"path": f"EntityTypes/{et_id}/DataBindings/{bid}.json", "payload": b64(b), "payloadType": "InlineBase64"})
print(f"  +{len(parts4)-len(parts3)} NTS bindings")
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts4}})
print(f"Result: {result.get('status') if result else 'None'}\n")

# Test 5: + TS Bindings
print("=== Test 5: + TS Bindings ===")
parts5 = list(parts4) if result and result.get("status") == "Succeeded" else list(parts3)
TS_PATH = Path("ontologies/SaintGobain/ontology-v2/bindings/timeseries")
for f in sorted(TS_PATH.glob("*.json")):
    b = json.loads(inject(f.read_text()))
    et_id = b.pop("entityTypeId")
    bid = b["id"]
    parts5.append({"path": f"EntityTypes/{et_id}/DataBindings/{bid}.json", "payload": b64(b), "payloadType": "InlineBase64"})
print(f"  +{len(parts5)-len(parts4 if result and result.get('status') == 'Succeeded' else parts3)} TS bindings")
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts5}})
print(f"Result: {result.get('status') if result else 'None'}\n")

# Test 6: + Contextualizations
print("=== Test 6: + Contextualizations ===")
last_good = parts5 if result and result.get("status") == "Succeeded" else parts4
parts6 = list(last_good)
CTX_PATH = Path("ontologies/SaintGobain/ontology-v2/contextualizations")
for f in sorted(CTX_PATH.glob("*.json")):
    ctx = json.loads(inject(f.read_text()))
    rel_id = ctx.pop("relationshipTypeId")
    cid = ctx["id"]
    parts6.append({"path": f"RelationshipTypes/{rel_id}/Contextualizations/{cid}.json", "payload": b64(ctx), "payloadType": "InlineBase64"})
print(f"  +{len(parts6)-len(last_good)} contextualizations")
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts6}})
print(f"Result: {result.get('status') if result else 'None'}\n")

print("=== DONE ===")
