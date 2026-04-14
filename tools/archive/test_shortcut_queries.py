"""Test property-based shortcut queries that avoid reserved words Product and Contains."""
import json
import urllib.request
import urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
graph_v2_id = "20d550fa-498e-4c6d-b0a6-b70308f1c072"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def gql(query):
    url = f"{API}/workspaces/{ws_id}/GraphModels/{graph_v2_id}/executeQuery?preview=true"
    data = json.dumps({"query": query}).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        result = json.loads(resp.read())
        if result.get("status", {}).get("code") == "00000":
            return result.get("result", {}).get("data", [])
        desc = result.get("status", {}).get("cause", {}).get("description", "")
        print(f"  GQL ERROR: {desc[:200]}")
        return None
    except urllib.error.HTTPError as exc:
        print(f"  HTTP {exc.code}")
        return None


print("=" * 60)
print("SHORTCUT PATH: Aachen → Customers (no Product/Contains)")
print("=" * 60)

# Step 1: Plant → ProductionLine (normal)
print("\n[Step 1] Lines at Aachen")
rows = gql('MATCH (p:Plant)-[:Has_Line]->(l:ProductionLine) WHERE p.Name = "Saint-Gobain Aachen Flat Glass" RETURN l.LineId')
line_ids = [r["l.LineId"] for r in rows]
print(f"  ✓ {line_ids}")

# Step 2: WorkOrder on those lines → get ProductIds (normal)
print("\n[Step 2] Work orders → ProductIds")
ids = ", ".join(f'"{x}"' for x in line_ids)
rows = gql(f'MATCH (wo:WorkOrder)-[:Assigned_To]->(l:ProductionLine) WHERE l.LineId IN [{ids}] RETURN wo.ProductId')
product_ids = list(set(r["wo.ProductId"] for r in rows))
print(f"  ✓ Products: {product_ids}")

# Step 3: SHORTCUT — SalesOrderLine filtered by ProductId directly (no relationship!)
print("\n[Step 3] SalesOrderLine by ProductId (SHORTCUT — avoids Product entity)")
ids = ", ".join(f'"{x}"' for x in product_ids)
rows = gql(f'MATCH (sol:SalesOrderLine) WHERE sol.ProductId IN [{ids}] RETURN sol.OrderId, sol.LineTotal')
if rows:
    order_ids = list(set(r["sol.OrderId"] for r in rows))
    revenue = sum(r.get("sol.LineTotal", 0) for r in rows)
    print(f"  ✓ {len(rows)} order lines → {len(order_ids)} orders, €{revenue:,.2f}")
else:
    print("  ✗ FAILED")
    exit(1)

# Step 4: SalesOrder → CustomerIds (normal, no reserved words)
print("\n[Step 4] SalesOrders → CustomerIds")
ids = ", ".join(f'"{x}"' for x in order_ids)
rows = gql(f'MATCH (so:SalesOrder) WHERE so.OrderId IN [{ids}] RETURN so.CustomerId, so.TotalValue')
customer_ids = list(set(r["so.CustomerId"] for r in rows))
print(f"  ✓ {len(customer_ids)} customers")

# Step 5: Customers (normal)
print("\n[Step 5] Customer details")
ids = ", ".join(f'"{x}"' for x in customer_ids)
rows = gql(f'MATCH (c:Customer) WHERE c.CustomerId IN [{ids}] RETURN c.Name, c.PriorityTier')
print(f"  ✓ {len(rows)} customers:")
for r in rows:
    print(f"    {r['c.Name']} ({r['c.PriorityTier']})")

print(f"\n{'='*60}")
print("SHORTCUT PATH WORKS — NO RESERVED WORDS USED!")
print(f"{'='*60}")
