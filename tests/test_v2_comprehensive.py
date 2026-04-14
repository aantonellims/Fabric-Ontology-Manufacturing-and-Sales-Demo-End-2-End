"""Comprehensive V2 Ontology & Data Agent test suite — simple to complex.

Tests GQL queries directly against the V2 graph model, organized by difficulty:
  Level 1: Single entity reads (all 11 types)
  Level 2: Single-hop relationships (V2 only)
  Level 3: Cross-domain bridges (V2 → V1)
  Level 4: Multi-hop traversals
  Level 5: Filtered + aggregated queries

Note: `Product` and `Contains` are GQL reserved words — must use backtick escaping.
"""
import json, urllib.request, socket, sys
from azure.identity import DefaultAzureCredential

socket.setdefaulttimeout(90)

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Find V2 graph model
items = json.loads(urllib.request.urlopen(
    urllib.request.Request(f"{API}/workspaces/{ws_id}/items?type=GraphModel", headers={"Authorization": f"Bearer {token}"})
).read()).get("value", [])
v2_gm = next((i for i in items if "V2" in i["displayName"]), None)
if not v2_gm:
    print("ERROR: No V2 graph model found!"); sys.exit(1)
gql_url = f"{API}/workspaces/{ws_id}/GraphModels/{v2_gm['id']}/executeQuery?preview=true"
print(f"Graph model: {v2_gm['displayName']}\n")

# ═══════════════════════════════════════════════════════════════
# TEST QUERIES — Simple to Complex
# ═══════════════════════════════════════════════════════════════

queries = [
    # ── LEVEL 1: Single entity reads ──────────────────────────
    ("L1", "All Plants (V1)", 
     "MATCH (p:Plant) RETURN p.Name, p.Country, p.Status ORDER BY p.Name"),

    ("L1", "All Customers (V2)", 
     "MATCH (c:Customer) RETURN c.Name, c.PriorityTier, c.Country, c.AnnualRevenue ORDER BY c.Name"),

    ("L1", "All Trucks (V2)", 
     "MATCH (t:Truck) RETURN t.TruckId, t.Carrier, t.CapacityTons, t.HomeBaseCity ORDER BY t.TruckId"),

    ("L1", "All SalesOrders (V2)", 
     "MATCH (so:SalesOrder) RETURN so.OrderId, so.Status, so.TotalValue, so.Priority ORDER BY so.OrderId"),

    ("L1", "All Shipments (V2)", 
     "MATCH (sh:Shipment) RETURN sh.ShipmentId, sh.Status, sh.DestinationCity, sh.OriginPlantId ORDER BY sh.ShipmentId"),

    ("L1", "All Products (V1, reserved word)", 
     "MATCH (pr:`Product`) RETURN pr.Name, pr.Category, pr.UnitPrice ORDER BY pr.Name"),

    ("L1", "All SalesOrderLines (V2)", 
     "MATCH (sol:SalesOrderLine) RETURN sol.LineId, sol.OrderId, sol.ProductId, sol.Quantity, sol.LineTotal ORDER BY sol.LineId"),

    # ── LEVEL 2: Single-hop V2 relationships ──────────────────
    ("L2", "Customer → SalesOrder (Places)", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder) RETURN c.Name, so.OrderId, so.Status, so.TotalValue LIMIT 15"),

    ("L2", "SalesOrder → SalesOrderLine (Contains)", 
     "MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) RETURN so.OrderId, sol.LineId, sol.ProductId, sol.LineTotal LIMIT 15"),

    ("L2", "SalesOrder → Shipment (Shipped_Via)", 
     "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment) RETURN so.OrderId, sh.ShipmentId, sh.Status, sh.DestinationCity LIMIT 15"),

    ("L2", "Shipment → Truck (Carried_By)", 
     "MATCH (sh:Shipment)-[:`Carried_By`]->(t:Truck) RETURN sh.ShipmentId, t.TruckId, t.Carrier, sh.Status LIMIT 15"),

    # ── LEVEL 3: Cross-domain bridges (V2 → V1) ──────────────
    ("L3", "BRIDGE: OrderLine → Product", 
     "MATCH (sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) RETURN sol.LineId, pr.Name, pr.Category, sol.Quantity, sol.LineTotal LIMIT 15"),

    ("L3", "BRIDGE: Shipment → Plant (origin)", 
     "MATCH (sh:Shipment)-[:`Departs_From`]->(p:Plant) RETURN sh.ShipmentId, p.Name, p.Country, sh.DestinationCity, sh.Status LIMIT 15"),

    # ── LEVEL 4: Multi-hop traversals ─────────────────────────
    ("L4", "Customer → Order → Shipment (2 hops)", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment) RETURN c.Name, so.OrderId, sh.ShipmentId, sh.Status LIMIT 15"),

    ("L4", "Customer → Order → Lines (2 hops)", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) RETURN c.Name, so.OrderId, sol.LineId, sol.LineTotal LIMIT 15"),

    ("L4", "Order → Shipment → Truck (2 hops)", 
     "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Carried_By`]->(t:Truck) RETURN so.OrderId, sh.ShipmentId, t.TruckId, t.Carrier LIMIT 15"),

    ("L4", "Order → Shipment → Plant (2 hops, bridge)", 
     "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant) RETURN so.OrderId, sh.ShipmentId, p.Name LIMIT 15"),

    ("L4", "Customer → Order → Line → Product (3 hops, bridge)", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) RETURN c.Name, so.OrderId, pr.Name, sol.Quantity LIMIT 15"),

    # ── LEVEL 5: Filtered queries ─────────────────────────────
    ("L5", "Bouygues Construction orders", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder) WHERE c.Name = 'Bouygues Construction' RETURN so.OrderId, so.Status, so.TotalValue, so.Priority"),

    ("L5", "Delayed shipments with trucks", 
     "MATCH (sh:Shipment)-[:`Carried_By`]->(t:Truck) WHERE sh.Status = 'Delayed' RETURN sh.ShipmentId, sh.DestinationCity, t.TruckId, t.Carrier"),

    ("L5", "Platinum customer orders", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder) WHERE c.PriorityTier = 'Platinum' RETURN c.Name, so.OrderId, so.Status, so.TotalValue ORDER BY c.Name"),

    ("L5", "Shipments from Aachen plant", 
     "MATCH (sh:Shipment)-[:`Departs_From`]->(p:Plant) WHERE p.Name = 'Saint-Gobain Aachen Flat Glass' RETURN sh.ShipmentId, sh.Status, sh.DestinationCity, sh.TruckId"),

    ("L5", "Products ordered by VW (3-hop + filter)", 
     "MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) WHERE c.Name = 'Volkswagen AG' RETURN pr.Name, sol.Quantity, sol.LineTotal"),

    ("L5", "InTransit shipments with plant + truck (3-hop + filter)", 
     "MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant) WHERE sh.Status = 'InTransit' RETURN so.OrderId, sh.ShipmentId, p.Name"),
]


# ═══════════════════════════════════════════════════════════════
# EXECUTE
# ═══════════════════════════════════════════════════════════════

results = {"L1": [0,0], "L2": [0,0], "L3": [0,0], "L4": [0,0], "L5": [0,0]}
current_level = ""

for level, label, query in queries:
    if level != current_level:
        current_level = level
        level_labels = {"L1": "SINGLE ENTITY READS", "L2": "SINGLE-HOP V2 RELATIONSHIPS",
                        "L3": "CROSS-DOMAIN BRIDGES", "L4": "MULTI-HOP TRAVERSALS", "L5": "FILTERED QUERIES"}
        print(f"\n{'═'*70}")
        print(f"  {level}: {level_labels[level]}")
        print(f"{'═'*70}")
    
    print(f"\n  [{level}] {label}")
    print(f"  GQL: {query[:100]}{'...' if len(query)>100 else ''}")
    
    body = json.dumps({"query": query}).encode()
    req = urllib.request.Request(gql_url, data=body, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=90)
        result = json.loads(resp.read())
        if result.get("status", {}).get("code") == "00000":
            data = result.get("result", {}).get("data", [])
            if data:
                print(f"  ✓ {len(data)} rows")
                for row in data[:3]:
                    print(f"    {row}")
                if len(data) > 3:
                    print(f"    ... ({len(data)-3} more)")
                results[level][0] += 1
            else:
                print(f"  ⚠ Query OK but 0 rows")
                results[level][1] += 1
        else:
            cause = result.get("status", {}).get("cause", {}).get("description", "")
            desc = result.get("status", {}).get("description", "")
            print(f"  ✗ {desc}")
            if cause:
                print(f"    Cause: {cause[:200]}")
            results[level][1] += 1
    except socket.timeout:
        print(f"  ✗ TIMEOUT (90s)")
        results[level][1] += 1
    except urllib.error.HTTPError as e:
        err = e.read().decode()[:300] if e.fp else ""
        print(f"  ✗ HTTP {e.code}: {err}")
        results[level][1] += 1
    except Exception as ex:
        print(f"  ✗ {type(ex).__name__}: {ex}")
        results[level][1] += 1


# ═══════════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════════

print(f"\n{'═'*70}")
print(f"  RESULTS SUMMARY")
print(f"{'═'*70}")
total_pass = 0
total_fail = 0
for level in ("L1", "L2", "L3", "L4", "L5"):
    p, f = results[level]
    total_pass += p
    total_fail += f
    level_labels = {"L1": "Single Entity", "L2": "Single-Hop Rel", "L3": "Cross-Domain Bridge",
                    "L4": "Multi-Hop", "L5": "Filtered"}
    icon = "✓" if f == 0 else "✗" if p == 0 else "◐"
    print(f"  {icon} {level} {level_labels[level]:20s}: {p}/{p+f} passed")

print(f"\n  TOTAL: {total_pass}/{total_pass+total_fail} passed")
print(f"{'═'*70}")
