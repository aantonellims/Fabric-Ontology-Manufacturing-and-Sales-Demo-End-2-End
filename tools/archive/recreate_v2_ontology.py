"""Nuclear option: delete V2 ontology+graph model, recreate with FULL definition in one push."""
import json, base64, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def api_get(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    return json.loads(urllib.request.urlopen(req).read())


def api_delete(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}, method="DELETE")
    return urllib.request.urlopen(req).status


def api_post_lro(url, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        raw = resp.read()
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "10"))
        if resp.status == 200 and raw and not loc:
            return json.loads(raw)
        if loc:
            return poll_lro(loc, ra)
        return {}
    except urllib.error.HTTPError as e:
        if e.code == 202:
            loc = e.headers.get("Location", "")
            ra = int(e.headers.get("Retry-After", "10"))
            if loc:
                return poll_lro(loc, ra)
            return {}
        print(f"  HTTP {e.code}: {e.read().decode()[:500]}")
        raise


def poll_lro(loc, delay=10):
    time.sleep(delay)
    for _ in range(30):
        req = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
        data = json.loads(urllib.request.urlopen(req).read())
        status = data.get("status", "")
        if status == "Succeeded":
            return data
        if status == "Failed":
            print(f"  LRO failed: {data.get('error')}")
            return data
        time.sleep(5)
    return None


# Step 1: Save the current full V2 definition
print("Step 1: Getting current V2 definition...")
v2_id = "8530db49-2487-47f9-8f63-902d85e99557"
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/getDefinition",
    headers=h, method="POST"
)
try:
    resp = urllib.request.urlopen(req)
    loc = resp.headers.get("Location", "")
    ra = int(resp.headers.get("Retry-After", "10"))
    time.sleep(ra)
    for _ in range(20):
        poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
        data = json.loads(urllib.request.urlopen(poll).read())
        if data.get("status") == "Succeeded":
            rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
            v2_def = json.loads(urllib.request.urlopen(rreq).read())
            break
        time.sleep(5)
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
                v2_def = json.loads(urllib.request.urlopen(rreq).read())
                break
            time.sleep(5)
    else:
        raise

parts = v2_def["definition"]["parts"]
et_names = []
for p in parts:
    if p["path"].startswith("EntityTypes/") and p["path"].endswith("/definition.json"):
        payload = json.loads(base64.b64decode(p["payload"]).decode())
        if payload.get("name"):
            et_names.append(payload["name"])
print(f"  Saved {len(parts)} parts with entities: {', '.join(et_names)}")

# Also save to disk for reference
with open("tools/v2_full_definition.json", "w") as f:
    decoded = []
    for p in parts:
        decoded.append({"path": p["path"], "payload": json.loads(base64.b64decode(p["payload"]).decode())})
    json.dump(decoded, f, indent=2)

# Step 2: Delete V2 graph model
print("\nStep 2: Deleting V2 graph model...")
items = api_get(f"{API}/workspaces/{ws_id}/items?type=GraphModel").get("value", [])
for item in items:
    if "V2" in item["displayName"]:
        status = api_delete(f"{API}/workspaces/{ws_id}/items/{item['id']}")
        print(f"  Deleted graph model {item['displayName']}: {status}")

# Step 3: Delete V2 ontology
print("\nStep 3: Deleting V2 ontology...")
status = api_delete(f"{API}/workspaces/{ws_id}/ontologies/{v2_id}")
print(f"  Deleted ontology: {status}")

# Step 4: Create new V2 ontology
print("\nStep 4: Creating new V2 ontology...")
result = api_post_lro(f"{API}/workspaces/{ws_id}/items", {
    "type": "Ontology",
    "displayName": "SG_ManufacturingOntology_V2",
    "description": "V2 Manufacturing + Sales/Logistics Ontology"
})
new_v2_id = result.get("id")
if not new_v2_id:
    # Look it up
    time.sleep(10)
    items = api_get(f"{API}/workspaces/{ws_id}/items?type=Ontology").get("value", [])
    v2_item = next((i for i in items if "V2" in i["displayName"]), None)
    new_v2_id = v2_item["id"] if v2_item else None

if not new_v2_id:
    print("  FAILED to create ontology!")
    exit(1)
print(f"  Created ontology: {new_v2_id}")

# Step 5: Push FULL definition in one shot
print(f"\nStep 5: Pushing full definition ({len(parts)} parts) in one shot...")
result = api_post_lro(
    f"{API}/workspaces/{ws_id}/ontologies/{new_v2_id}/updateDefinition",
    {"definition": {"parts": parts}}
)
status = result.get("status", "unknown") if result else "unknown"
print(f"  Result: {status}")

if status == "Failed":
    print(f"  Error: {result.get('error')}")
    exit(1)

# Step 6: Update config
print(f"\nStep 6: Updating config.json...")
config = json.load(open("ontologies/SaintGobain/config.json"))
config["ontologyV2"]["id"] = new_v2_id
with open("ontologies/SaintGobain/config.json", "w") as f:
    json.dump(config, f, indent=4)
print(f"  ontologyV2.id = {new_v2_id}")

# Step 7: Verify graph model was created
print(f"\nStep 7: Verifying graph model...")
time.sleep(5)
items = api_get(f"{API}/workspaces/{ws_id}/items?type=GraphModel").get("value", [])
for item in items:
    print(f"  {item['id']} - {item['displayName']}")

print("\nDone! Wait 30 seconds then run: python tests/test_v2_gql.py")
