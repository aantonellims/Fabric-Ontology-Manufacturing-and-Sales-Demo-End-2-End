"""Deploy V2 ontology with timeseriesProperties stripped from entity types.

The Fabric Ontology API no longer accepts timeseriesProperties in entity type
definitions during updateDefinition. TS properties are registered when
TimeSeries bindings are pushed instead.
"""
import json, base64, time, copy, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
CONFIG_PATH = Path("ontologies/SaintGobain/config.json")
ONTOLOGY_V2_PATH = Path("ontologies/SaintGobain/ontology-v2")

with open(CONFIG_PATH) as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
ont_name = config["ontologyV2"]["name"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()

def inject(text):
    return (text
        .replace("__WORKSPACE_ID__", config["workspace"]["id"])
        .replace("__LAKEHOUSE_ID__", config["lakehouse"]["id"])
        .replace("__EVENTHOUSE_ID__", config["eventhouse"]["id"])
        .replace("__KQL_QUERY_URI__", config["kqlDatabase"]["queryServiceUri"])
        .replace("__KQL_DB_NAME__", config["kqlDatabase"]["name"]))

def load_json_dir(directory):
    results = []
    if not directory.exists():
        return results
    for f in sorted(directory.glob("*.json")):
        results.append(json.loads(inject(f.read_text(encoding="utf-8"))))
    return results

def clean_entity(et):
    """Strip nulls and timeseriesProperties for API compat."""
    cleaned = copy.deepcopy(et)
    # Remove timeseriesProperties — they'll be registered by TS bindings
    cleaned["timeseriesProperties"] = []
    # Strip null fields from properties
    for prop in cleaned.get("properties", []):
        for key in list(prop.keys()):
            if prop[key] is None:
                del prop[key]
    # Remove baseEntityTypeId if null
    if cleaned.get("baseEntityTypeId") is None:
        del cleaned["baseEntityTypeId"]
    return cleaned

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
            err = exc.read().decode() if exc.fp else ""
            print(f"  HTTP {exc.code}: {err[:300]}")
            return {"status": "Failed"}
    if loc:
        time.sleep(ra)
        for _ in range(30):
            op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
            s = op.get("status", "")
            if s == "Succeeded":
                return op
            if s == "Failed":
                print(f"  FAILED: {json.dumps(op.get('error', {}))[:300]}")
                return op
            time.sleep(5)
    return {"status": "unknown"}

# Build parts
parts = [
    {"path": ".platform", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Ontology", "displayName": ont_name},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
    }), "payloadType": "InlineBase64"},
    {"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"},
]

# Entity types (cleaned — no TS properties)
entity_types = load_json_dir(ONTOLOGY_V2_PATH / "entity-types")
for et in entity_types:
    cleaned = clean_entity(et)
    parts.append({"path": f"EntityTypes/{cleaned['id']}/definition.json", "payload": b64(cleaned), "payloadType": "InlineBase64"})

# NTS bindings
nts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "nontimeseries")
for b in nts_bindings:
    et_id = b.pop("entityTypeId")
    parts.append({"path": f"EntityTypes/{et_id}/DataBindings/{b['id']}.json", "payload": b64(b), "payloadType": "InlineBase64"})

# TS bindings
ts_bindings = load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "timeseries")
for b in ts_bindings:
    et_id = b.pop("entityTypeId")
    parts.append({"path": f"EntityTypes/{et_id}/DataBindings/{b['id']}.json", "payload": b64(b), "payloadType": "InlineBase64"})

# Relationships
relationships = load_json_dir(ONTOLOGY_V2_PATH / "relationships")
for rel in relationships:
    parts.append({"path": f"RelationshipTypes/{rel['id']}/definition.json", "payload": b64(rel), "payloadType": "InlineBase64"})

# Contextualizations
contextualizations = load_json_dir(ONTOLOGY_V2_PATH / "contextualizations")
for ctx in contextualizations:
    rel_id = ctx.pop("relationshipTypeId")
    parts.append({"path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx['id']}.json", "payload": b64(ctx), "payloadType": "InlineBase64"})

et_count = sum(1 for p in parts if "/definition.json" in p["path"] and "EntityTypes/" in p["path"])
rel_count = sum(1 for p in parts if "/definition.json" in p["path"] and "RelationshipTypes/" in p["path"])
bind_count = sum(1 for p in parts if "DataBindings/" in p["path"])
ctx_count = sum(1 for p in parts if "Contextualizations/" in p["path"])
print(f"V2 Ontology: {et_count} entities, {rel_count} relationships, {bind_count} bindings, {ctx_count} contextualizations, {len(parts)} total parts")

# Deploy
print(f"\nPushing to {ont_v2_id}...")
result = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"\nResult: {result.get('status')}")

if result.get("status") == "Succeeded":
    # Update config
    config["ontologyV2"]["id"] = ont_v2_id
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)
    print(f"\n✓ V2 Ontology deployed successfully!")
    print(f"  ID: {ont_v2_id}")
    print(f"  Note: timeseriesProperties stripped from entity types (API compat fix)")
