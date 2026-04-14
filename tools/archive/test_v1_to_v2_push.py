"""Test: push the EXACT V1 deployed definition to V2 ontology to isolate format issues."""
import json, base64, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token

ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v1_id = "72c7c916-df43-40e5-ba7b-833ffd063a71"

# Step 1: Get V1 definition
print("Getting V1 definition...")
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/ontologies/{v1_id}/getDefinition",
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
            presp = urllib.request.urlopen(poll)
            data = json.loads(presp.read())
            if data.get("status") == "Succeeded":
                rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                v1_def = json.loads(urllib.request.urlopen(rreq).read())
                break
            time.sleep(5)
    else:
        v1_def = json.loads(raw) if raw else None
except urllib.error.HTTPError as e:
    if e.code == 202:
        loc = e.headers.get("Location", "")
        ra = int(e.headers.get("Retry-After", "10"))
        time.sleep(ra)
        for _ in range(20):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            presp = urllib.request.urlopen(poll)
            data = json.loads(presp.read())
            if data.get("status") == "Succeeded":
                rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                v1_def = json.loads(urllib.request.urlopen(rreq).read())
                break
            time.sleep(5)
    else:
        raise

parts = v1_def["definition"]["parts"]
print(f"V1 has {len(parts)} parts")

# Step 2: Find or create V2 ontology
print("Looking for V2 ontology...")
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/items?type=Ontology",
    headers={"Authorization": f"Bearer {token}"}
)
items = json.loads(urllib.request.urlopen(req).read()).get("value", [])
v2 = next((i for i in items if "V2" in i["displayName"]), None)

if v2:
    v2_id = v2["id"]
    print(f"Found existing V2: {v2_id}")
else:
    print("Creating V2 ontology...")
    body = json.dumps({"type": "Ontology", "displayName": "SG_ManufacturingOntology_V2"}).encode()
    req = urllib.request.Request(
        f"{API}/workspaces/{ws_id}/items",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
        raw = resp.read()
        loc = resp.headers.get("Location", "")
        result = json.loads(raw) if raw else {}
        v2_id = result.get("id")
        if resp.status == 202 or (loc and not v2_id):
            # LRO — wait then look up
            time.sleep(30)
            req2 = urllib.request.Request(f"{API}/workspaces/{ws_id}/items?type=Ontology", headers={"Authorization": f"Bearer {token}"})
            items2 = json.loads(urllib.request.urlopen(req2).read()).get("value", [])
            v2 = next((i for i in items2 if "V2" in i["displayName"]), None)
            v2_id = v2["id"] if v2 else None
    except urllib.error.HTTPError as e:
        if e.code == 202:
            loc = e.headers.get("Location", "")
            time.sleep(30)
            for _ in range(10):
                poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
                data = json.loads(urllib.request.urlopen(poll).read())
                if data.get("status") in ("Succeeded", "Running"):
                    break
                time.sleep(5)
        # Look it up
        req = urllib.request.Request(f"{API}/workspaces/{ws_id}/items?type=Ontology", headers={"Authorization": f"Bearer {token}"})
        items = json.loads(urllib.request.urlopen(req).read()).get("value", [])
        v2 = next((i for i in items if "V2" in i["displayName"]), None)
        v2_id = v2["id"] if v2 else None

    if not v2_id:
        print("Failed to create V2")
        exit(1)
    print(f"Created V2: {v2_id}")

# Step 3: Push V1 definition to V2
print(f"Pushing V1 definition ({len(parts)} parts) to V2 ontology {v2_id}...")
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
    ra = int(resp.headers.get("Retry-After", "10"))
except urllib.error.HTTPError as e:
    loc = e.headers.get("Location", "")
    ra = int(e.headers.get("Retry-After", "10"))
    if e.code != 202:
        print(f"HTTP {e.code}: {e.read().decode()[:500]}")
        exit(1)

if loc:
    time.sleep(ra)
    for attempt in range(30):
        poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
        data = json.loads(urllib.request.urlopen(poll).read())
        status = data.get("status", "")
        if status == "Succeeded":
            print(f"SUCCESS! V1 definition pushed to V2 ontology")
            break
        if status == "Failed":
            print(f"FAILED: {json.dumps(data.get('error', {}))}")
            break
        print(f"  Attempt {attempt+1}: {status}")
        time.sleep(5)
    else:
        print("Timed out waiting for LRO")
