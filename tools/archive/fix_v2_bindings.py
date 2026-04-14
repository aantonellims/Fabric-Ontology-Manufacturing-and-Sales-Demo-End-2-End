"""Fix V2 definition: add missing Customer binding, fix dbo schema, re-push."""
import json, base64, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v2_id = "063d3b53-342a-44c2-a8c7-94754656f9df"
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
config = json.load(open("ontologies/SaintGobain/config.json"))


def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()


# Load saved definition
saved = json.load(open("tools/v2_full_definition.json"))

# Fix 1: Change all "dbo" schemas to null (match V1 pattern)
fixed = 0
for item in saved:
    if "DataBindings/" in item["path"]:
        src = item["payload"].get("dataBindingConfiguration", {}).get("sourceTableProperties", {})
        if src.get("sourceSchema") == "dbo":
            src["sourceSchema"] = None
            fixed += 1
    if "Contextualizations/" in item["path"]:
        tbl = item["payload"].get("dataBindingTable", {})
        if tbl.get("sourceSchema") == "dbo":
            tbl["sourceSchema"] = None
            fixed += 1
print(f"Fixed {fixed} dbo→null schema references")

# Fix 2: Add missing Customer NTS binding
customer_binding = {
    "id": "a1000007-0000-0000-0000-000000000001",
    "dataBindingConfiguration": {
        "dataBindingType": "NonTimeSeries",
        "propertyBindings": [
            {"sourceColumnName": "CustomerId", "targetPropertyId": "201000000000001"},
            {"sourceColumnName": "Name", "targetPropertyId": "201000000000002"},
            {"sourceColumnName": "Region", "targetPropertyId": "201000000000003"},
            {"sourceColumnName": "Country", "targetPropertyId": "201000000000004"},
            {"sourceColumnName": "Segment", "targetPropertyId": "201000000000005"},
            {"sourceColumnName": "AnnualRevenue", "targetPropertyId": "201000000000006"},
            {"sourceColumnName": "PriorityTier", "targetPropertyId": "201000000000007"},
            {"sourceColumnName": "ContactEmail", "targetPropertyId": "201000000000008"},
            {"sourceColumnName": "ContactPhone", "targetPropertyId": "201000000000009"},
        ],
        "sourceTableProperties": {
            "sourceType": "LakehouseTable",
            "workspaceId": config["workspace"]["id"],
            "itemId": config["lakehouse"]["id"],
            "sourceTableName": "DIM_CUSTOMER",
            "sourceSchema": None,
        }
    }
}

# Check if already exists
has_customer_binding = any(
    "101000000000001/DataBindings/" in item["path"]
    for item in saved
)
if not has_customer_binding:
    saved.append({
        "path": "EntityTypes/101000000000001/DataBindings/a1000007-0000-0000-0000-000000000001.json",
        "payload": customer_binding,
    })
    print("Added missing Customer NTS binding")
else:
    print("Customer binding already exists")

# Rebuild parts
parts = []
for item in saved:
    parts.append({
        "path": item["path"],
        "payload": b64(item["payload"]),
        "payloadType": "InlineBase64",
    })
print(f"Total parts: {len(parts)}")

# Save fixed definition
with open("tools/v2_full_definition.json", "w") as f:
    json.dump(saved, f, indent=2)

# Push
print(f"\nPushing fixed definition to {v2_id}...")
body = json.dumps({"definition": {"parts": parts}}).encode()
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/updateDefinition",
    data=body, headers=h, method="POST"
)
try:
    resp = urllib.request.urlopen(req)
    loc = resp.headers.get("Location", "")
    ra = int(resp.headers.get("Retry-After", "5"))
except urllib.error.HTTPError as e:
    loc = e.headers.get("Location", "")
    ra = int(e.headers.get("Retry-After", "5"))
    if e.code != 202:
        print(f"HTTP {e.code}: {e.read().decode()[:500]}")
        exit(1)

if loc:
    time.sleep(ra)
    for _ in range(30):
        poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
        data = json.loads(urllib.request.urlopen(poll).read())
        status = data.get("status", "")
        if status == "Succeeded":
            print(f"✓ Definition pushed successfully!")
            break
        if status == "Failed":
            print(f"✗ Failed: {data.get('error')}")
            exit(1)
        time.sleep(5)

print("\nWait 5+ minutes for graph to load, then: python tests/test_v2_gql.py")
