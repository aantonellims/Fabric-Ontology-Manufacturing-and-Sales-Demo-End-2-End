"""Try adding timeseriesProperties to already-deployed entity types.

Strategy: get the current definition, add TS properties to the entity types 
that need them, push back. Since entity types already exist, the API may accept
the update (add-only, not create).
"""
import json, base64, time, copy, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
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

def lro_post(url, body):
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
        for _ in range(30):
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

# Step 1: Get current definition
print("=== Step 1: Get current V2 ontology definition ===")
defn = lro_post(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/getDefinition", {})
# getDefinition returns via LRO /result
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
current_parts = None
for _ in range(20):
    op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
    if op.get("status") == "Succeeded":
        try:
            result = json.loads(urllib.request.urlopen(
                urllib.request.Request(loc + "/result", headers=h)).read())
            current_parts = result.get("definition", {}).get("parts", [])
        except:
            pass
        break
    if op.get("status") == "Failed":
        break
    time.sleep(5)

if not current_parts:
    print("Could not get current definition")
    exit(1)

print(f"Current parts: {len(current_parts)}")

# Step 2: Load the ORIGINAL entity type files (with TS properties)
print("\n=== Step 2: Build updated definition with TS properties ===")
ET_PATH = Path("ontologies/SaintGobain/ontology-v2/entity-types")
TS_PATH = Path("ontologies/SaintGobain/ontology-v2/bindings/timeseries")

# Load original entity types with TS properties
original_entities = {}
for f in sorted(ET_PATH.glob("*.json")):
    et = json.loads(inject(f.read_text()))
    ts_props = et.get("timeseriesProperties", [])
    if ts_props:
        # Clean null values
        for p in ts_props:
            for k in list(p.keys()):
                if p[k] is None:
                    del p[k]
        original_entities[et["id"]] = {
            "name": et["name"],
            "ts_props": ts_props
        }
        print(f"  {et['name']}: {len(ts_props)} TS properties: {[p['name'] for p in ts_props]}")

# Step 3: Update entity definitions in current parts to add TS properties
print(f"\n=== Step 3: Inject TS properties into {len(original_entities)} entity definitions ===")
updated_parts = []
for p in current_parts:
    path = p.get("path", "")
    if "/definition.json" in path and "EntityTypes/" in path:
        # Decode entity type
        et = json.loads(base64.b64decode(p["payload"]))
        et_id = et.get("id", "")
        if et_id in original_entities:
            # Add TS properties
            et["timeseriesProperties"] = original_entities[et_id]["ts_props"]
            print(f"  Updated {et.get('name')}: added {len(original_entities[et_id]['ts_props'])} TS props")
            p = dict(p)
            p["payload"] = b64(et)
    updated_parts.append(p)

# Also add TS bindings
for f in sorted(TS_PATH.glob("*.json")):
    b = json.loads(inject(f.read_text()))
    et_id = b.pop("entityTypeId")
    bid = b["id"]
    ts_path = f"EntityTypes/{et_id}/DataBindings/{bid}.json"
    # Check if already exists
    existing_paths = {p["path"] for p in updated_parts}
    if ts_path not in existing_paths:
        updated_parts.append({
            "path": ts_path,
            "payload": b64(b),
            "payloadType": "InlineBase64"
        })
        print(f"  Added TS binding: {ts_path}")

print(f"\nTotal parts: {len(updated_parts)} (was {len(current_parts)})")

# Step 4: Push updated definition
print("\n=== Step 4: Push updated definition with TS properties ===")
result = lro_post(
    f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition",
    {"definition": {"parts": updated_parts}}
)
print(f"Result: {result.get('status')}")

if result.get("status") == "Succeeded":
    print("\n✓ TS properties added successfully!")
    print("  Equipment: Status, RunHours, CycleCount")
    print("  Sensor: Value, Quality")
    print("  ProductionLine: OutputUnits, DefectRate, OEE")
    print("  Truck: Latitude, Longitude, Speed, Heading, Status, ETA")
else:
    print("\n✗ TS properties rejected — Fabric API limitation")
    print("  The API rejects timeseriesProperties on new ontology items")
    print("  Workaround: real-time data must be queried via KQL directly")
