"""Deep diagnostic: Check Operations Agent actual playbook mappings and verify data matches."""
import json
import urllib.request
import sys
sys.path.insert(0, "deploy")
from fabric_helpers import get_fabric_token, get_fabric_headers, get_item_definition, b64_decode, fabric_get
from azure.identity import DefaultAzureCredential

config = json.load(open("ontologies/SaintGobain/config.json"))
ws = config["workspace"]["id"]
iid = config["operationsAgent"]["id"]
api_base = config.get("apiBase", "https://api.fabric.microsoft.com/v1")
query_uri = config["kqlDatabase"]["queryServiceUri"]
db_name = config["kqlDatabase"]["name"]

# Get Fabric token and definition
t = get_fabric_token()
h = get_fabric_headers(t)

print("=" * 70)
print("DEEP DIAGNOSTIC: Operations Agent")
print("=" * 70)

# 1. Full playbook ontology definitions (column mappings)
d = get_item_definition(ws, iid, h)
parts = d.get("definition", {}).get("parts", [])
cfg = None
for p in parts:
    if p["path"] == "Configurations.json":
        cfg = b64_decode(p["payload"])
        break

if not cfg:
    print("ERROR: No Configurations.json!")
    sys.exit(1)

pb = cfg.get("playbook", {})
ontology = pb.get("OntologyDefinitions", {})
rules = pb.get("RuleDefinitions", {})

print("\n[1] ONTOLOGY COLUMN MAPPINGS")
print("-" * 50)
for name, defn in ontology.items():
    dtype = defn.get("$type", "")
    if dtype == "data":
        col = defn.get("DataLink", {})
        print(f"  Property: {name}")
        print(f"    Type: {dtype}")
        print(f"    IRI: {defn.get('IRI', '')}")
        print(f"    DomainClassIRI: {defn.get('DomainClassIRI', '')}")
        if isinstance(col, dict):
            print(f"    DataLink type: {col.get('$type', '')}")
            for k, v in col.items():
                if k != "$type":
                    print(f"    DataLink.{k}: {v}")
        print()
    elif dtype == "class":
        print(f"  Class: {name}")
        print(f"    Table: {defn.get('DataLink', {}).get('TableName', 'N/A')}")
        print()
    elif dtype == "object":
        print(f"  Relationship: {name}")
        print(f"    Domain: {defn.get('DomainClassIRI', '')}")
        print(f"    Range: {defn.get('RangeClassIRI', '')}")
        print()

# 2. Full rule details
print("\n[2] RULE DEFINITIONS (full detail)")
print("-" * 50)
for rid, rule in rules.items():
    print(f"\n  Rule: {rule.get('Name', rid)}")
    print(f"  ID: {rid}")
    
    # Class expression
    ce = rule.get("ClassExpression", {})
    print(f"  ClassExpression type: {ce.get('$type', '')}")
    expr = ce.get("Expression", "")
    print(f"  Expression: {expr[:200]}")
    
    # Rule condition
    rc = rule.get("RuleCondition", {})
    print(f"  RuleCondition:")
    print(f"    type: {rc.get('$type', '')}")
    print(f"    DataPropertyName: {rc.get('DataPropertyName', '')}")
    if "Value" in rc:
        print(f"    Value: {rc['Value']}")
    if "Threshold" in rc:
        print(f"    Threshold: {rc['Threshold']}")
    
    # Action binding
    ab = rule.get("ActionBinding", {})
    print(f"  ActionBinding:")
    print(f"    ActionId: {ab.get('ActionId', '')}")
    print(f"    Name: {ab.get('Name', '')}")
    params = ab.get("ParameterBindings", ab.get("parameterBindings", []))
    if params:
        print(f"    ParameterBindings:")
        if isinstance(params, list):
            for item in params:
                print(f"      {json.dumps(item)}")
        elif isinstance(params, dict):
            for pk, pv in params.items():
                print(f"      {pk}: {pv}")

# 3. Check actual KQL data vs rule expectations
print("\n\n[3] KQL DATA vs RULE EXPECTATIONS")
print("-" * 50)

credential = DefaultAzureCredential()
kusto_token = credential.get_token("https://api.kusto.windows.net/.default").token

def run_kql(kql):
    body = json.dumps({"db": db_name, "csl": kql}).encode("utf-8")
    req = urllib.request.Request(
        f"{query_uri}/v1/rest/query", data=body,
        headers={"Authorization": f"Bearer {kusto_token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read())
        tables = result.get("Tables", [])
        if tables:
            return [c["ColumnName"] for c in tables[0].get("Columns", [])], tables[0].get("Rows", [])
        return [], []

# SensorTelemetry
print("\n  SensorTelemetry columns:")
cols, rows = run_kql("SensorTelemetry | getschema")
for r in rows:
    print(f"    {r[0]}: {r[2]}")

print("\n  High values (>1100):")
cols, rows = run_kql("SensorTelemetry | where Value > 1100 | order by Timestamp desc | take 5 | project SensorId, Timestamp, Value")
for r in rows:
    print(f"    {r}")

# EquipmentStatus
print("\n  EquipmentStatus columns:")
cols, rows = run_kql("EquipmentStatus | getschema")
for r in rows:
    print(f"    {r[0]}: {r[2]}")

print("\n  Fault/Maintenance status:")
cols, rows = run_kql("EquipmentStatus | where OperatingStatus in ('Fault', 'Maintenance') | order by Timestamp desc | take 5 | project EquipmentId, Timestamp, OperatingStatus")
for r in rows:
    print(f"    {r}")

# ProductionMetrics
print("\n  ProductionMetrics columns:")
cols, rows = run_kql("ProductionMetrics | getschema")
for r in rows:
    print(f"    {r[0]}: {r[2]}")

print("\n  Low efficiency (<0.75):")
cols, rows = run_kql("ProductionMetrics | where Efficiency < 0.75 | order by Timestamp desc | take 5 | project LineId, Timestamp, Efficiency")
for r in rows:
    print(f"    {r}")

# 4. Try to check if Operations Agent has run recently
print("\n\n[4] OPERATIONS AGENT STATUS")
print("-" * 50)

# Check via Fabric API - try to get the agent's status/activity
try:
    url = f"{api_base}/workspaces/{ws}/items/{iid}"
    item = fabric_get(url, h)
    print(f"  displayName: {item.get('displayName')}")
    print(f"  type: {item.get('type')}")
    for k, v in item.items():
        if k not in ("displayName", "type", "id", "workspaceId"):
            print(f"  {k}: {v}")
except Exception as e:
    print(f"  Error getting item: {e}")

# Try the activity/state endpoint
for endpoint in [
    f"{api_base}/workspaces/{ws}/items/{iid}/getState",
    f"{api_base}/workspaces/{ws}/operationsAgents/{iid}",
    f"{api_base}/workspaces/{ws}/items/{iid}/jobs",
]:
    try:
        result = fabric_get(endpoint, h)
        print(f"\n  GET {endpoint.split('/v1/')[-1]}:")
        print(f"    {json.dumps(result, indent=4)[:500]}")
    except Exception as e:
        err = str(e)
        if hasattr(e, "read"):
            err = e.read().decode()[:200]
        print(f"\n  GET {endpoint.split('/v1/')[-1]}: {err}")
