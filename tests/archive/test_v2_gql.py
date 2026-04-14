"""Test V2 ontology GQL queries — validates cross-domain relationships work."""
import json, urllib.request, socket, time
from azure.identity import DefaultAzureCredential

socket.setdefaulttimeout(60)

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# First, find the V2 ontology's graph model
print("Finding V2 graph model...")
items_req = urllib.request.Request(
    f"{API}/workspaces/{ws_id}/items?type=GraphModel",
    headers=h
)
items = json.loads(urllib.request.urlopen(items_req).read()).get("value", [])
print(f"Found {len(items)} graph models:")
for item in items:
    print(f"  {item['id']} - {item['displayName']}")

# The graph model name typically matches the ontology name
v2_gm = next((i for i in items if "V2" in i["displayName"]), None)
if not v2_gm:
    print("\nERROR: No V2 graph model found!")
    exit(1)

gm_id = v2_gm["id"]
gql_url = f"{API}/workspaces/{ws_id}/GraphModels/{gm_id}/executeQuery?preview=true"
print(f"\nUsing graph model: {v2_gm['displayName']} ({gm_id})")

# Test queries
queries = [
    # V1 queries (should still work)
    ("V1: All Plants", "MATCH (p:Plant) RETURN p.Name, p.Country LIMIT 5"),
    ("V1: Plant→Line", "MATCH (p:Plant)-[]->(l:ProductionLine) RETURN p.Name, l.Name LIMIT 5"),
    
    # V2 queries
    ("V2: All Customers", "MATCH (c:Customer) RETURN c.Name, c.PriorityTier, c.Country LIMIT 10"),
    ("V2: All SalesOrders", "MATCH (so:SalesOrder) RETURN so.OrderId, so.Status, so.TotalValue LIMIT 10"),
    ("V2: All Trucks", "MATCH (t:Truck) RETURN t.TruckId, t.Carrier, t.CapacityTons LIMIT 10"),
    ("V2: All Shipments", "MATCH (sh:Shipment) RETURN sh.ShipmentId, sh.Status, sh.DestinationCity LIMIT 10"),
    
    # Cross-domain queries
    ("V2: Customer→Order", "MATCH (c:Customer)-[:Places]->(so:SalesOrder) RETURN c.Name, so.OrderId, so.Status LIMIT 10"),
    ("V2: Order→Lines", "MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) WHERE so.OrderId = 'SG-SO-001' RETURN sol.LineId, sol.ProductId, sol.LineTotal"),
    ("BRIDGE: OrderLine→Product", "MATCH (sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) RETURN sol.LineId, pr.Name, sol.Quantity LIMIT 10"),
    ("BRIDGE: Shipment→Plant", "MATCH (sh:Shipment)-[:`Departs_From`]->(p:Plant) RETURN sh.ShipmentId, p.Name LIMIT 10"),
    ("V2: Shipment→Truck", "MATCH (sh:Shipment)-[:`Carried_By`]->(t:Truck) RETURN sh.ShipmentId, t.TruckId, t.Carrier LIMIT 10"),
    ("V2: Order→Shipment", "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment) RETURN so.OrderId, sh.ShipmentId, sh.Status LIMIT 10"),
]

passed = 0
failed = 0
for label, query in queries:
    print(f"\n{'='*60}")
    print(f"GQL: {label}")
    print(f"  {query}")
    print(f"{'='*60}")
    body = json.dumps({"query": query}).encode()
    req = urllib.request.Request(gql_url, data=body, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=60)
        result = json.loads(resp.read())
        if result.get("status", {}).get("code") == "00000":
            data = result.get("result", {}).get("data", [])
            print(f"  ✓ {len(data)} rows returned")
            for row in data[:5]:
                print(f"    {row}")
            if len(data) > 0:
                passed += 1
            else:
                print(f"  ⚠ No data returned (query ok but empty)")
                failed += 1
        else:
            print(f"  ✗ Error: {result.get('status', {}).get('description', str(result))}")
            failed += 1
    except urllib.error.HTTPError as e:
        err_body = e.read().decode() if e.fp else ""
        print(f"  ✗ HTTP {e.code}: {err_body[:300]}")
        failed += 1
    except socket.timeout:
        print(f"  ✗ TIMEOUT (60s)")
        failed += 1
    except Exception as ex:
        print(f"  ✗ {type(ex).__name__}: {ex}")
        failed += 1

print(f"\n{'='*60}")
print(f"Results: {passed} passed, {failed} failed out of {len(queries)}")
print(f"{'='*60}")
