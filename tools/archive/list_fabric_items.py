"""List graph models and test V2 GQL via Data Agent."""
import json, urllib.request
from azure.identity import DefaultAzureCredential

token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws = "e66952f9-431f-45db-bfd4-56e31413ffd9"
h = {"Authorization": f"Bearer {token}"}
API = "https://api.fabric.microsoft.com/v1"

# List all graph models
url = f"{API}/workspaces/{ws}/items?type=GraphModel"
items = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=h)).read()).get("value", [])
print("Graph Models:")
for i in items:
    print(f"  {i['id']} - {i['displayName']}")

# List all ontologies
url2 = f"{API}/workspaces/{ws}/items?type=Ontology"
items2 = json.loads(urllib.request.urlopen(urllib.request.Request(url2, headers=h)).read()).get("value", [])
print("\nOntologies:")
for i in items2:
    print(f"  {i['id']} - {i['displayName']}")

# List data agents
url3 = f"{API}/workspaces/{ws}/items?type=DataAgent"
items3 = json.loads(urllib.request.urlopen(urllib.request.Request(url3, headers=h)).read()).get("value", [])
print("\nData Agents:")
for i in items3:
    print(f"  {i['id']} - {i['displayName']}")
