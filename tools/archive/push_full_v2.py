"""Push saved V2 definition to the new ontology, update config, and update data agent."""
import json, base64, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
new_v2_id = "063d3b53-342a-44c2-a8c7-94754656f9df"
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Load saved definition
saved = json.load(open("tools/v2_full_definition.json"))
# Re-encode to parts format
parts = []
for item in saved:
    parts.append({
        "path": item["path"],
        "payload": base64.b64encode(json.dumps(item["payload"], indent=2).encode()).decode(),
        "payloadType": "InlineBase64",
    })
print(f"Loaded {len(parts)} parts from saved definition")

# Count entities
et_names = [item["payload"].get("name") for item in saved 
            if item["path"].startswith("EntityTypes/") and item["path"].endswith("/definition.json") and item["payload"].get("name")]
print(f"Entities: {', '.join(et_names)}")

# Push definition
print(f"\nPushing full definition to {new_v2_id}...")
body = json.dumps({"definition": {"parts": parts}}).encode()
req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/ontologies/{new_v2_id}/updateDefinition",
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

# Update config
config = json.load(open("ontologies/SaintGobain/config.json"))
config["ontologyV2"]["id"] = new_v2_id
with open("ontologies/SaintGobain/config.json", "w") as f:
    json.dump(config, f, indent=4)
print(f"Config updated: ontologyV2.id = {new_v2_id}")

# Also update data agent V2 to point to new ontology
print("\nUpdating Data Agent V2 to point to new ontology...")
import subprocess
result = subprocess.run(["python", "deploy/deploy_data_agent_v2.py"], capture_output=True, text=True)
print(result.stdout)
if result.returncode != 0:
    print(f"Data agent update stderr: {result.stderr[:500]}")

print("\nDone! Wait 30s then run: python tests/test_v2_gql.py")
