"""Re-push the full V2 ontology definition to refresh the graph model schema."""
import json, base64, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v2_id = "8530db49-2487-47f9-8f63-902d85e99557"
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def get_current_def():
    req = urllib.request.Request(
        f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/getDefinition",
        headers=h, method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "10"))
        if resp.status == 202 or loc:
            time.sleep(ra)
            for _ in range(20):
                poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
                data = json.loads(urllib.request.urlopen(poll).read())
                if data.get("status") == "Succeeded":
                    rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                    return json.loads(urllib.request.urlopen(rreq).read())
                time.sleep(5)
        return json.loads(resp.read())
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
                    return json.loads(urllib.request.urlopen(rreq).read())
                time.sleep(5)
        raise


# Get current full definition
print("Getting current V2 definition...")
current = get_current_def()
parts = current["definition"]["parts"]

# Count what we have
et_count = sum(1 for p in parts if p["path"].startswith("EntityTypes/") and p["path"].endswith("/definition.json"))
rel_count = sum(1 for p in parts if p["path"].startswith("RelationshipTypes/") and p["path"].endswith("/definition.json"))
bind_count = sum(1 for p in parts if "DataBindings/" in p["path"])
ctx_count = sum(1 for p in parts if "Contextualizations/" in p["path"])
print(f"Parts: {len(parts)} total ({et_count} entities, {rel_count} rels, {bind_count} bindings, {ctx_count} ctxs)")

# List entity names
for p in parts:
    if p["path"].startswith("EntityTypes/") and p["path"].endswith("/definition.json"):
        payload = json.loads(base64.b64decode(p["payload"]).decode())
        name = payload.get("name", "?")
        print(f"  Entity: {name}")

# Re-push the EXACT same definition to force graph model refresh
print(f"\nRe-pushing {len(parts)} parts to refresh graph model schema...")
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
            print(f"✓ Definition re-pushed successfully - graph model should refresh")
            break
        if status == "Failed":
            print(f"✗ Failed: {json.dumps(data.get('error', {}))}")
            break
        time.sleep(5)
