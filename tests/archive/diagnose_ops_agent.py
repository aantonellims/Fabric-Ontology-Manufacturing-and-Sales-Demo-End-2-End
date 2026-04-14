"""Diagnose why Operations Agent isn't triggering Teams/Power Automate."""
import json
import sys
sys.path.insert(0, "deploy")
from fabric_helpers import (
    get_fabric_token, get_fabric_headers, get_item_definition, b64_decode, fabric_get
)

config = json.load(open("ontologies/SaintGobain/config.json"))
ws = config["workspace"]["id"]
iid = config["operationsAgent"]["id"]
api_base = config.get("apiBase", "https://api.fabric.microsoft.com/v1")
t = get_fabric_token()
h = get_fabric_headers(t)

# 1. Check item status
print("=" * 60)
print("DIAGNOSING OPERATIONS AGENT")
print("=" * 60)

print("\n[1] Item status...")
item = fabric_get(f"{api_base}/workspaces/{ws}/items/{iid}", h)
print(f"    Name: {item.get('displayName')}")
print(f"    Type: {item.get('type')}")
print(f"    State: {item.get('state', 'N/A')}")

# 2. Get definition
print("\n[2] Deployed configuration...")
d = get_item_definition(ws, iid, h)
parts = d.get("definition", {}).get("parts", [])
cfg = None
for p in parts:
    if p["path"] == "Configurations.json":
        cfg = b64_decode(p["payload"])
        break

if not cfg:
    print("    ERROR: No Configurations.json found!")
    sys.exit(1)

inner = cfg.get("configuration", cfg)

# 3. shouldRun
sr = cfg.get("shouldRun")
print(f"    shouldRun: {sr}")
if not sr:
    print("    >>> PROBLEM: Agent is PAUSED. Set shouldRun=true in portal.")

# 4. Recipients
print("\n[3] Recipients (Teams notification)...")
recipients = inner.get("recipients", cfg.get("recipients", None))
if recipients:
    print(f"    recipients: {json.dumps(recipients, indent=6)}")
else:
    print("    recipients: NOT CONFIGURED")
    print("    >>> PROBLEM: No recipientUserId. Go to portal → SG-OperationsAgent → Recipients → Add yourself")

# config.json value
cfg_recipient = config.get("operationsAgent", {}).get("recipientUserId")
print(f"    config.json recipientUserId: {cfg_recipient}")

# 5. Actions / Power Automate
print("\n[4] Actions (Power Automate)...")
actions = inner.get("actions", {})
if isinstance(actions, dict):
    for k, v in actions.items():
        print(f"    Action key: {k}")
        print(f"      kind: {v.get('kind')}")
        print(f"      displayName: {v.get('displayName')}")
        conn = v.get("connectionString") or v.get("flowUrl") or v.get("flowId")
        print(f"      connectionString/flowUrl: {conn}")
        params = v.get("parameters", [])
        if isinstance(params, list):
            pnames = [p.get("name") for p in params]
        else:
            pnames = list(params.keys())
        print(f"      parameters: {pnames}")
else:
    print(f"    actions (raw): {json.dumps(actions)[:300]}")

pa_conn = config.get("operationsAgent", {}).get("powerAutomateConnectionString")
print(f"\n    config.json powerAutomateConnectionString: {pa_conn}")
if not pa_conn:
    print("    >>> INFO: connectionString is null in config.json")
    print("    >>> The PA flow must be linked in the Fabric portal UI")

# 6. Playbook check
print("\n[5] Playbook...")
pb = cfg.get("playbook", None)
if pb:
    if isinstance(pb, dict):
        # Check if it has KQL queries (sign of a generated playbook)
        pb_str = json.dumps(pb)
        print(f"    Playbook size: {len(pb_str)} chars")
        has_queries = "Queries" in pb_str or "query" in pb_str.lower()
        has_ontology = "OntologyDefinitions" in pb_str
        print(f"    Has queries: {has_queries}")
        print(f"    Has ontology definitions: {has_ontology}")
        if not has_queries:
            print("    >>> PROBLEM: Playbook has no KQL queries - agent won't detect anomalies")
            print("    >>> Go to portal → SG-OperationsAgent → Generate Playbook")
    else:
        print(f"    Playbook: {str(pb)[:200]}")
else:
    print("    Playbook: NOT GENERATED")
    print("    >>> PROBLEM: No playbook. Go to portal → SG-OperationsAgent → Generate Playbook")

# 7. Check KQL for recent data
print("\n[6] Recent KQL data (last 30 min)...")
import urllib.request
import urllib.error
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
kusto_token = credential.get_token("https://api.kusto.windows.net/.default").token
query_uri = config["kqlDatabase"]["queryServiceUri"]
db_name = config["kqlDatabase"]["name"]

kql = "SensorTelemetry | where Timestamp > ago(30m) | summarize count() by SensorId | order by count_ desc"
body = json.dumps({"db": db_name, "csl": kql}).encode("utf-8")
req = urllib.request.Request(
    f"{query_uri}/v1/rest/query",
    data=body,
    headers={"Authorization": f"Bearer {kusto_token}", "Content-Type": "application/json"},
    method="POST"
)
try:
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read())
        tables = result.get("Tables", [])
        if tables and tables[0].get("Rows"):
            for row in tables[0]["Rows"]:
                print(f"    {row[0]}: {row[1]} rows")
        else:
            print("    No data in last 30 minutes")
            print("    >>> INFO: If no recent data, Operations Agent has nothing to detect")
except Exception as e:
    print(f"    KQL query failed: {e}")

# Summary
print("\n" + "=" * 60)
print("DIAGNOSIS SUMMARY")
print("=" * 60)
issues = []
if not sr:
    issues.append("shouldRun is false — agent is paused")
if not recipients:
    issues.append("No recipient configured — no Teams notifications")
if not pb or (isinstance(pb, dict) and "Queries" not in json.dumps(pb) and "query" not in json.dumps(pb).lower()):
    issues.append("Playbook has no KQL queries — agent cannot detect anomalies")

if issues:
    print("\nISSUES FOUND:")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")
else:
    print("\nNo obvious issues found. Check:")
    print("  - Power Automate flow is enabled and the trigger is connected")
    print("  - Operations Agent evaluation cycle (1-5 min)")
    print("  - Portal: SG-OperationsAgent → Activity log for recent evaluations")
