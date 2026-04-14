"""Diagnose L5 failures — verify data paths exist and test workaround queries."""
import json, urllib.request, socket
from azure.identity import DefaultAzureCredential

socket.setdefaulttimeout(90)

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

items = json.loads(urllib.request.urlopen(
    urllib.request.Request(f"{API}/workspaces/{ws_id}/items?type=GraphModel", headers={"Authorization": f"Bearer {token}"})
).read()).get("value", [])
v2_gm = next(i for i in items if "V2" in i["displayName"])
gql_url = f"{API}/workspaces/{ws_id}/GraphModels/{v2_gm['id']}/executeQuery?preview=true"


def gql(label, query):
    body = json.dumps({"query": query}).encode()
    req = urllib.request.Request(gql_url, data=body, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=90)
        result = json.loads(resp.read())
        if result.get("status", {}).get("code") == "00000":
            data = result.get("result", {}).get("data", [])
            print(f"\n✓ {label}: {len(data)} rows")
            for row in data[:5]:
                print(f"  {row}")
            return data
        else:
            cause = result.get("status", {}).get("cause", {}).get("description", "")
            print(f"\n✗ {label}: {cause[:200]}")
            return []
    except Exception as ex:
        print(f"\n✗ {label}: {ex}")
        return []


print("=" * 70)
print("  DIAGNOSING L5 FAILURES")
print("=" * 70)

# ── Test 1: Is Has_Line working? ──
print("\n--- V1 Has_Line relationship check ---")
gql("Has_Line (V1)", "MATCH (p:Plant)-[:`Has_Line`]->(l:ProductionLine) RETURN p.Name, l.Name LIMIT 3")
gql("Untyped Plant→Line", "MATCH (p:Plant)-[]->(l:ProductionLine) RETURN p.Name, l.Name LIMIT 3")

# ── Test 2: What connects to Aachen? ──
print("\n--- What connects TO/FROM Aachen? ---")
gql("Shipments FROM Aachen",
    "MATCH (sh:Shipment)-[:`Departs_From`]->(p:Plant) WHERE p.Name = 'Saint-Gobain Aachen Flat Glass' "
    "RETURN sh.ShipmentId, sh.Status, sh.DestinationCity")

# ── Test 3: Can we trace Shipment → Order → Lines → Product? ──
print("\n--- Aachen: Shipment → Order → Lines → Product (reverse path) ---")
gql("Aachen orders via shipments",
    "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant) "
    "WHERE p.Name = 'Saint-Gobain Aachen Flat Glass' "
    "RETURN so.OrderId, sh.ShipmentId, so.TotalValue")

gql("Aachen order lines via shipments",
    "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant) "
    "WHERE p.Name = 'Saint-Gobain Aachen Flat Glass' "
    "RETURN so.OrderId, so.TotalValue")

# ── Test 4: Full Aachen revenue trace ──
print("\n--- FULL Aachen revenue at risk (Shipment path) ---")
# SalesOrder → Shipped_Via → Shipment → Departs_From → Plant(Aachen)
# + SalesOrder → Contains → SalesOrderLine → For_Product → Product
gql("Orders shipped from Aachen + their products",
    "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant), "
    "(so)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) "
    "WHERE p.Name = 'Saint-Gobain Aachen Flat Glass' "
    "RETURN so.OrderId, pr.Name, sol.Quantity, sol.LineTotal, so.TotalValue")

# ── Test 5: Trace SG-SO-004 specifically ──
print("\n--- FULL TRACE: SG-SO-004 ---")
gql("SG-SO-004 customer",
    "MATCH (c:Customer)-[:Places]->(so:SalesOrder) WHERE so.OrderId = 'SG-SO-004' RETURN c.Name, c.PriorityTier")

gql("SG-SO-004 order lines + products",
    "MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) "
    "WHERE so.OrderId = 'SG-SO-004' RETURN sol.LineId, pr.Name, sol.Quantity, sol.LineTotal")

gql("SG-SO-004 shipment + truck",
    "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Carried_By`]->(t:Truck) "
    "WHERE so.OrderId = 'SG-SO-004' RETURN sh.ShipmentId, sh.Status, t.TruckId, t.Carrier")

gql("SG-SO-004 shipment → plant",
    "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant) "
    "WHERE so.OrderId = 'SG-SO-004' RETURN sh.ShipmentId, p.Name, sh.DestinationCity")

print("\n" + "=" * 70)
print("  DIAGNOSIS COMPLETE")
print("=" * 70)
