"""Delete any V2 ontology leftovers and reset config."""
import json, urllib.request
from azure.identity import DefaultAzureCredential

token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws = "e66952f9-431f-45db-bfd4-56e31413ffd9"

# List all ontologies
url = f"https://api.fabric.microsoft.com/v1/workspaces/{ws}/items?type=Ontology"
req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
resp = urllib.request.urlopen(req)
items = json.loads(resp.read()).get("value", [])
for item in items:
    print(f"  {item['id']} - {item['displayName']}")

# Delete any V2 ontology
for item in items:
    if "V2" in item["displayName"]:
        del_url = f"https://api.fabric.microsoft.com/v1/workspaces/{ws}/ontologies/{item['id']}"
        req = urllib.request.Request(del_url, headers={"Authorization": f"Bearer {token}"}, method="DELETE")
        resp = urllib.request.urlopen(req)
        print(f"  Deleted {item['displayName']}: {resp.status}")

# Reset config
c = json.load(open("ontologies/SaintGobain/config.json"))
c["ontologyV2"]["id"] = None
with open("ontologies/SaintGobain/config.json", "w") as f:
    json.dump(c, f, indent=4)
print("Config reset")
