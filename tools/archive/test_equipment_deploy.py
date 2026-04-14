"""Try deploying Equipment with cleaned-up schema (no null fields)."""
import json, base64, time, urllib.request, urllib.error, copy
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

def clean_entity(et):
    """Strip null values from properties and timeseriesProperties."""
    cleaned = copy.deepcopy(et)
    for prop_list in ["properties", "timeseriesProperties"]:
        if prop_list in cleaned:
            for prop in cleaned[prop_list]:
                for key in list(prop.keys()):
                    if prop[key] is None:
                        del prop[key]
    return cleaned

base_parts = [
    {"path": ".platform", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Ontology", "displayName": ont_name},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000001"},
    }), "payloadType": "InlineBase64"},
    {"path": "definition.json", "payload": b64({}), "payloadType": "InlineBase64"},
]

# Load equipment as-is
raw = open("ontologies/SaintGobain/ontology-v2/entity-types/equipment.json").read()
raw = raw.replace("__WORKSPACE_ID__", config["workspace"]["id"])
equipment = json.loads(raw)

# Test 1: As-is (expected to fail)
print("Test 1: Equipment as-is")
parts = list(base_parts) + [{"path": f"EntityTypes/{equipment['id']}/definition.json", "payload": b64(equipment), "payloadType": "InlineBase64"}]
r = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"  {r.get('status')}")

# Test 2: Cleaned (no null fields)
print("Test 2: Equipment cleaned (no nulls)")
cleaned = clean_entity(equipment)
parts = list(base_parts) + [{"path": f"EntityTypes/{cleaned['id']}/definition.json", "payload": b64(cleaned), "payloadType": "InlineBase64"}]
r = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"  {r.get('status')}")

# Test 3: No timeseriesProperties
print("Test 3: Equipment without timeseriesProperties")
no_ts = copy.deepcopy(cleaned)
no_ts["timeseriesProperties"] = []
parts = list(base_parts) + [{"path": f"EntityTypes/{no_ts['id']}/definition.json", "payload": b64(no_ts), "payloadType": "InlineBase64"}]
r = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"  {r.get('status')}")

# Test 4: Empty timeseries + no baseEntityTypeId
print("Test 4: Equipment minimal (no baseEntityTypeId, no nulls, empty ts)")
minimal = {
    "id": equipment["id"],
    "namespace": "usertypes",
    "name": "Equipment",
    "entityIdParts": equipment["entityIdParts"],
    "displayNamePropertyId": equipment["displayNamePropertyId"],
    "namespaceType": "Custom",
    "visibility": "Visible",
    "properties": [{"id": p["id"], "name": p["name"], "valueType": p["valueType"]} for p in equipment["properties"]],
    "timeseriesProperties": []
}
parts = list(base_parts) + [{"path": f"EntityTypes/{minimal['id']}/definition.json", "payload": b64(minimal), "payloadType": "InlineBase64"}]
r = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"  {r.get('status')}")

# Test 5: With timeseries but minimal properties
if r.get("status") == "Succeeded":
    print("Test 5: Equipment minimal + timeseries properties")
    with_ts = copy.deepcopy(minimal)
    with_ts["timeseriesProperties"] = [{"id": p["id"], "name": p["name"], "valueType": p["valueType"]} for p in equipment["timeseriesProperties"]]
    parts = list(base_parts) + [{"path": f"EntityTypes/{with_ts['id']}/definition.json", "payload": b64(with_ts), "payloadType": "InlineBase64"}]
    r = lro(f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/updateDefinition", {"definition": {"parts": parts}})
    print(f"  {r.get('status')}")
