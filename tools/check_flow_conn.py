"""Check and fix Power Automate flow connection statuses."""
import json, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

ENV_ID = "Default-bd87d1c7-540b-4037-9451-8c6708dc9233"
FLOW_ID = "10abc6d1-2d82-45dc-a1a2-f03a403b4bff"

f = json.load(open("tools/flow_definition.json"))
conn_refs = f.get("properties", {}).get("connectionReferences", {})
print("Connection References:")
for name, ref in conn_refs.items():
    conn_name = ref.get("connectionName", "?")
    api = ref.get("apiId", "?").split("/")[-1]
    statuses = ref.get("statuses", [])
    print(f"  {name}:")
    print(f"    API: {api}")
    print(f"    Connection: {conn_name}")
    print(f"    Statuses: {statuses}")

# Check if the trigger connection (dataactivator) is authenticated
print("\n--- Checking Fabric Activator connection ---")
token = DefaultAzureCredential().get_token("https://service.flow.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}"}

# List connections
conn_url = f"https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/{ENV_ID}/connections?api-version=2016-11-01"
req = urllib.request.Request(conn_url, headers=h)
try:
    resp = urllib.request.urlopen(req)
    connections = json.loads(resp.read())
    print(f"\nFound {len(connections.get('value', []))} connections:")
    for conn in connections.get("value", []):
        name = conn.get("name", "?")
        api = conn.get("properties", {}).get("apiId", "?").split("/")[-1]
        status = conn.get("properties", {}).get("statuses", [])
        display = conn.get("properties", {}).get("displayName", "?")
        print(f"  {display} ({api}): {status}")
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}: {e.read().decode()[:300]}")
