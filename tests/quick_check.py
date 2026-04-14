"""Quick check: Operations Agent state, recipient, playbook, action."""
import json, sys
sys.path.insert(0, "deploy")
from fabric_helpers import get_fabric_token, get_fabric_headers, get_item_definition, b64_decode, fabric_get

config = json.load(open("ontologies/SaintGobain/config.json"))
ws = config["workspace"]["id"]
iid = config["operationsAgent"]["id"]
api = config.get("apiBase", "https://api.fabric.microsoft.com/v1")
t = get_fabric_token()
h = get_fabric_headers(t)

# Agent state
r = fabric_get(f"{api}/workspaces/{ws}/operationsAgents/{iid}", h)
state = r.get("properties", {}).get("state", "UNKNOWN")
print(f"Agent state: {state}")

# Definition
d = get_item_definition(ws, iid, h)
parts = d.get("definition", {}).get("parts", [])
for p in parts:
    if p["path"] == "Configurations.json":
        cfg = b64_decode(p["payload"])
        inner = cfg.get("configuration", cfg)

        recip = inner.get("recipient", cfg.get("recipient", "NONE"))
        sr = cfg.get("shouldRun")
        print(f"Recipient: {recip}")
        print(f"shouldRun: {sr}")

        pb = cfg.get("playbook", {})
        if isinstance(pb, dict):
            rules = pb.get("RuleDefinitions", {})
            print(f"Playbook rules: {len(rules)}")
            for rid, rule in rules.items():
                print(f"  - {rule.get('Name', rid)}")
        else:
            print(f"Playbook: {str(pb)[:100]}")

        actions = inner.get("actions", {})
        for aid, act in actions.items():
            kind = act.get("kind", "?")
            name = act.get("displayName", "?")
            print(f"Action: {name} (id={aid[:20]}) kind={kind}")
