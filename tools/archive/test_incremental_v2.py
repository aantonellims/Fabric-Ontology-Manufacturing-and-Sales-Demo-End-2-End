"""Incrementally add V2 entities to V1 definition to find what breaks."""
import json, base64, time, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v2_id = "8530db49-2487-47f9-8f63-902d85e99557"  # ontology with V1 definition already pushed

CONFIG = json.load(open("ontologies/SaintGobain/config.json"))
ONTOLOGY_V2_PATH = Path("ontologies/SaintGobain/ontology-v2")


def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()


def inject(text):
    return (text
        .replace("__WORKSPACE_ID__", CONFIG["workspace"]["id"])
        .replace("__LAKEHOUSE_ID__", CONFIG["lakehouse"]["id"])
        .replace("__EVENTHOUSE_ID__", CONFIG["eventhouse"]["id"])
        .replace("__KQL_QUERY_URI__", CONFIG["kqlDatabase"]["queryServiceUri"])
        .replace("__KQL_DB_NAME__", CONFIG["kqlDatabase"]["name"]))


def push_def(parts):
    body = json.dumps({"definition": {"parts": parts}}).encode()
    req = urllib.request.Request(
        f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/updateDefinition",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "5"))
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
        ra = int(e.headers.get("Retry-After", "5"))
        if e.code != 202:
            return f"HTTP {e.code}: {e.read().decode()[:500]}"

    if loc:
        time.sleep(ra)
        for _ in range(30):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            data = json.loads(urllib.request.urlopen(poll).read())
            status = data.get("status", "")
            if status == "Succeeded":
                return "SUCCESS"
            if status == "Failed":
                return f"FAILED: {json.dumps(data.get('error', {}))}"
            time.sleep(5)
    return "TIMEOUT"


# Get current V1 definition from the V2 ontology
print("Getting current definition from V2 ontology...")
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/getDefinition",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    method="POST"
)
try:
    resp = urllib.request.urlopen(req)
    raw = resp.read()
    loc = resp.headers.get("Location", "")
    ra = int(resp.headers.get("Retry-After", "10"))
    if resp.status == 202 and loc:
        time.sleep(ra)
        for _ in range(20):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            data = json.loads(urllib.request.urlopen(poll).read())
            if data.get("status") == "Succeeded":
                rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                current_def = json.loads(urllib.request.urlopen(rreq).read())
                break
            time.sleep(5)
    else:
        current_def = json.loads(raw) if raw else None
except urllib.error.HTTPError as e:
    if e.code == 202:
        loc = e.headers.get("Location", "")
        ra = int(e.headers.get("Retry-After", "10"))
        time.sleep(ra)
        for _ in range(20):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            data = json.loads(urllib.request.urlopen(poll).read())
            if data.get("status") == "Succeeded":
                rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                current_def = json.loads(urllib.request.urlopen(rreq).read())
                break
            time.sleep(5)
    else:
        raise

base_parts = current_def["definition"]["parts"]
print(f"Base: {len(base_parts)} parts")

# Now add ONE V2 entity at a time
customer_et = json.loads(inject(Path("ontologies/SaintGobain/ontology-v2/entity-types/customer.json").read_text()))
customer_binding = json.loads(inject(Path("ontologies/SaintGobain/ontology-v2/bindings/nontimeseries/customer.json").read_text()))

# Test 1: Add Customer entity type only (no binding)
print("\n--- Test 1: Add Customer entity (raw, no $schema) ---")
test_parts = list(base_parts)
test_parts.append({
    "path": f"EntityTypes/{customer_et['id']}/definition.json",
    "payload": b64(customer_et),
    "payloadType": "InlineBase64",
})
result = push_def(test_parts)
print(f"Result: {result}")

if "FAILED" in str(result):
    # Test 2: Add $schema to entity 
    print("\n--- Test 2: Add Customer entity WITH $schema ---")
    customer_et["$schema"] = "https://developer.microsoft.com/json-schemas/fabric/item/ontology/entityType/1.0.0/schema.json"
    test_parts2 = list(base_parts)
    test_parts2.append({
        "path": f"EntityTypes/{customer_et['id']}/definition.json",
        "payload": b64(customer_et),
        "payloadType": "InlineBase64",
    })
    result2 = push_def(test_parts2)
    print(f"Result: {result2}")
