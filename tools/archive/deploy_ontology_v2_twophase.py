"""Deploy V2 ontology in TWO phases:
Phase 1: Entity types (with TS properties) + Relationships only
Phase 2: Bindings + Contextualizations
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

def clean_props(props):
    """Strip null fields from property dicts."""
    cleaned = []
    for p in props:
        c = {k: v for k, v in p.items() if v is not None}
        cleaned.append(c)
    return cleaned

def clean_entity(et):
    """Clean entity for API: strip nulls, REMOVE TS properties (API rejects them on new items)."""
    cleaned = copy.deepcopy(et)
    if cleaned.get("baseEntityTypeId") is None:
        cleaned.pop("baseEntityTypeId", None)
    cleaned["properties"] = clean_props(cleaned.get("properties", []))
    cleaned["timeseriesProperties"] = []  # API rejects TS properties on updateDefinition
    return cleaned

def lro(url, body, label=""):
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
            print(f"  HTTP {exc.code}: {err[:400]}")
            return {"status": "Failed"}
    if loc:
        time.sleep(ra)
        for i in range(30):
            op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
            s = op.get("status", "")
            if s == "Succeeded":
                return op
            if s == "Failed":
                err = op.get("error", {})
                msg = err.get("message", "") if isinstance(err, dict) else str(err)
                print(f"  FAILED: {msg[:400]}")
                return op
            time.sleep(5)
    return {"status": "unknown"}

print(f"V2 Ontology: {ont_v2_id}")

# ═══════════════════════════════════════════════
# Phase 1: Entity types + Relationships ONLY
# ═══════════════════════════════════════════════
print("\n=== Phase 1: Entity Types + Relationships ===")
parts1 = [
    {"path": ".platform", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Ontology", "displayName": ont_name},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
    }), "payloadType": "InlineBase64"},
    {"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"},
]

entity_types = load_json_dir(ONTOLOGY_V2_PATH / "entity-types")
for et in entity_types:
    cleaned = clean_entity(et)
    parts1.append({"path": f"EntityTypes/{cleaned['id']}/definition.json", "payload": b64(cleaned), "payloadType": "InlineBase64"})

relationships = load_json_dir(ONTOLOGY_V2_PATH / "relationships")
for rel in relationships:
    parts1.append({"path": f"RelationshipTypes/{rel['id']}/definition.json", "payload": b64(rel), "payloadType": "InlineBase64"})

print(f"  {len(entity_types)} entities, {len(relationships)} relationships, {len(parts1)} total parts")
r1 = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts1}}, "Phase 1")
print(f"  Result: {r1.get('status')}")

if r1.get("status") != "Succeeded":
    print("\nPhase 1 failed — cannot continue")
    exit(1)

# ═══════════════════════════════════════════════
# Phase 2: Add Bindings + Contextualizations
# ═══════════════════════════════════════════════
print("\n=== Phase 2: + Bindings + Contextualizations ===")
parts2 = list(parts1)

# NTS bindings only (TS bindings skipped — no TS properties to bind to)
for b in load_json_dir(ONTOLOGY_V2_PATH / "bindings" / "nontimeseries"):
    et_id = b.pop("entityTypeId")
    parts2.append({"path": f"EntityTypes/{et_id}/DataBindings/{b['id']}.json", "payload": b64(b), "payloadType": "InlineBase64"})

# Contextualizations
for ctx in load_json_dir(ONTOLOGY_V2_PATH / "contextualizations"):
    rel_id = ctx.pop("relationshipTypeId")
    parts2.append({"path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx['id']}.json", "payload": b64(ctx), "payloadType": "InlineBase64"})

bind_count = sum(1 for p in parts2 if "DataBindings/" in p["path"])
ctx_count = sum(1 for p in parts2 if "Contextualizations/" in p["path"])
print(f"  +{bind_count} bindings, +{ctx_count} contextualizations, {len(parts2)} total parts")
r2 = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts2}}, "Phase 2")
print(f"  Result: {r2.get('status')}")

if r2.get("status") == "Succeeded":
    config["ontologyV2"]["id"] = ont_v2_id
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)
    print(f"\n✓ V2 Ontology fully deployed!")
else:
    print(f"\nPhase 2 failed — entities and relationships are deployed but bindings need fixing")
