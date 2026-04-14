"""Create V2 ontology with retry for 409 name conflict."""
import json, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws = "e66952f9-431f-45db-bfd4-56e31413ffd9"
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

for attempt in range(10):
    body = json.dumps({"type": "Ontology", "displayName": "SG_ManufacturingOntology_V2"}).encode()
    req = urllib.request.Request(f"{API}/workspaces/{ws}/items", data=body, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        loc = resp.headers.get("Location", "")
        if resp.status == 202 and loc:
            print("  LRO accepted, waiting...")
            time.sleep(30)
        # Check if created
        items_req = urllib.request.Request(f"{API}/workspaces/{ws}/items?type=Ontology", headers={"Authorization": f"Bearer {token}"})
        items = json.loads(urllib.request.urlopen(items_req).read()).get("value", [])
        v2 = next((i for i in items if "V2" in i["displayName"]), None)
        if v2:
            print(f"Created: {v2['id']}")
            # Update config
            config = json.load(open("ontologies/SaintGobain/config.json"))
            config["ontologyV2"]["id"] = v2["id"]
            with open("ontologies/SaintGobain/config.json", "w") as f:
                json.dump(config, f, indent=4)
            print(f"Config updated")
            break
    except urllib.error.HTTPError as e:
        msg = e.read().decode()[:200]
        print(f"Attempt {attempt+1}: HTTP {e.code} - waiting 30s...")
        time.sleep(30)
else:
    print("Failed after 10 attempts")
