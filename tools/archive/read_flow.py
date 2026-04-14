"""Read and update Power Automate flow via Management API."""
import json, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

# Flow details from the portal URL
ENV_ID = "Default-bd87d1c7-540b-4037-9451-8c6708dc9233"
FLOW_ID = "10abc6d1-2d82-45dc-a1a2-f03a403b4bff"

# Get token for Power Automate API
token = DefaultAzureCredential().get_token("https://service.flow.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Try to get the flow definition
API = f"https://api.flow.microsoft.com/providers/Microsoft.ProcessSimple/environments/{ENV_ID}/flows/{FLOW_ID}"

print("Fetching flow definition...")
req = urllib.request.Request(API, headers=h)
try:
    resp = urllib.request.urlopen(req)
    flow = json.loads(resp.read())
    print(f"Flow: {flow.get('properties', {}).get('displayName', '?')}")
    print(f"State: {flow.get('properties', {}).get('state', '?')}")
    
    # Save full definition
    with open("tools/flow_definition.json", "w") as f:
        json.dump(flow, f, indent=2)
    print("Saved to tools/flow_definition.json")
    
    # Show structure
    defn = flow.get("properties", {}).get("definition", {})
    triggers = defn.get("triggers", {})
    actions = defn.get("actions", {})
    print(f"\nTriggers: {list(triggers.keys())}")
    print(f"Actions: {list(actions.keys())}")
    
    # Show invoke agent action if present
    for name, action in actions.items():
        atype = action.get("type", "")
        print(f"\n  Action: {name} (type={atype})")
        if "inputs" in action:
            inputs = action["inputs"]
            if isinstance(inputs, dict):
                for k in inputs:
                    val = str(inputs[k])[:200]
                    print(f"    {k}: {val}")

except urllib.error.HTTPError as e:
    err = e.read().decode()[:500] if e.fp else ""
    print(f"HTTP {e.code}: {err}")
    
    if e.code == 401 or e.code == 403:
        print("\nTrying with management.azure.com scope...")
        token2 = DefaultAzureCredential().get_token("https://management.azure.com/.default").token
        h2 = {"Authorization": f"Bearer {token2}", "Content-Type": "application/json"}
        
        API2 = f"https://management.azure.com/providers/Microsoft.ProcessSimple/environments/{ENV_ID}/flows/{FLOW_ID}?api-version=2016-11-01"
        req2 = urllib.request.Request(API2, headers=h2)
        try:
            resp2 = urllib.request.urlopen(req2)
            flow2 = json.loads(resp2.read())
            print(f"Flow: {flow2.get('properties', {}).get('displayName', '?')}")
            with open("tools/flow_definition.json", "w") as f:
                json.dump(flow2, f, indent=2)
            print("Saved to tools/flow_definition.json")
        except urllib.error.HTTPError as e2:
            print(f"HTTP {e2.code}: {e2.read().decode()[:300]}")
