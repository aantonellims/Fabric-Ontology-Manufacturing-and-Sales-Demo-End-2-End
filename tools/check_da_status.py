"""Quick check: test Data Agent session APIs for both V1 and V2."""
import json, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Test V1 Data Agent
v1_id = "b1b3c2fa-79f4-4551-ae0f-a07e06c2cf93"  # from workspace listing
da_v2_id = config["dataAgentV2"]["id"]

for label, agent_id in [("V1", v1_id), ("V2", da_v2_id)]:
    print(f"\n{'='*60}")
    print(f"Testing {label} Data Agent: {agent_id}")
    print(f"{'='*60}")
    
    endpoints = [
        f"{API}/workspaces/{ws_id}/dataAgents/{agent_id}/sessions",
        f"{API}/workspaces/{ws_id}/dataAgents/{agent_id}/conversations",
        f"{API}/workspaces/{ws_id}/dataAgents/{agent_id}/query",
    ]
    
    for url in endpoints:
        path = url.split(agent_id)[1]
        try:
            req = urllib.request.Request(url, data=json.dumps({}).encode(), headers=h, method="POST")
            resp = urllib.request.urlopen(req)
            result = json.loads(resp.read())
            print(f"  POST ...{path} → {resp.status}: {json.dumps(result)[:200]}")
        except urllib.error.HTTPError as exc:
            err = exc.read().decode() if exc.fp else ""
            print(f"  POST ...{path} → {exc.code}: {err[:200]}")

    # Also try GET on the agent itself
    try:
        get_url = f"{API}/workspaces/{ws_id}/items/{agent_id}"
        req = urllib.request.Request(get_url, headers=h)
        resp = urllib.request.urlopen(req)
        item = json.loads(resp.read())
        print(f"\n  Item type: {item.get('type')}, name: {item.get('displayName')}, state: {item.get('state')}")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"\n  GET item → {exc.code}: {err[:200]}")
    
    # Try getDefinition
    try:
        def_url = f"{API}/workspaces/{ws_id}/dataAgents/{agent_id}/getDefinition"
        req = urllib.request.Request(def_url, headers=h, method="POST")
        resp = urllib.request.urlopen(req)
        defn = json.loads(resp.read())
        parts = defn.get("definition", {}).get("parts", [])
        print(f"  Definition parts: {len(parts)}")
        for p in parts:
            print(f"    {p.get('path')}")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        if exc.code == 202:
            loc = exc.headers.get("Location", "")
            print(f"  Definition: 202 LRO → {loc[:100]}")
        else:
            print(f"  getDefinition → {exc.code}: {err[:200]}")
