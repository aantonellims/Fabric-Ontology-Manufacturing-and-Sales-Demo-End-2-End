"""FINAL VALIDATION: Complete cross-domain traversal test with correct GQL syntax.

Simulates exactly what the Data Agent V2 should do when asked:
"Which customers order products from the Aachen plant?"

Uses backtick-escaped reserved words: `Product`, `Contains`
"""
import json
import urllib.request
import urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
graph_v2_id = "c0fed42a-2160-4d55-b1e2-2a24770dd0d7"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def gql(query):
    url = f"{API}/workspaces/{ws_id}/GraphModels/{graph_v2_id}/executeQuery?preview=true"
    data = json.dumps({"query": query}).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        result = json.loads(resp.read())
        code = result.get("status", {}).get("code", "?")
        if code == "00000":
            return result.get("result", {}).get("data", [])
        else:
            desc = result.get("status", {}).get("cause", {}).get("description", "")
            print(f"  GQL ERROR: {desc[:200]}")
            return None
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  HTTP {exc.code}: {err[:200]}")
        return None


print("=" * 60)
print("CROSS-DOMAIN TRAVERSAL: Aachen Plant → Customers")
print("  (Simulates Data Agent V2 Pattern C)")
print("=" * 60)

# Step 1: Find production lines at Aachen
print("\n[Step 1] Find production lines at Aachen")
rows = gql('MATCH (p:Plant)-[:Has_Line]->(l:ProductionLine) WHERE p.Name = "Saint-Gobain Aachen Flat Glass" RETURN l.LineId, l.Name')
if not rows:
    print("  FAILED — cannot proceed")
    exit(1)
line_ids = [r["l.LineId"] for r in rows]
print(f"  ✓ {len(line_ids)} lines: {line_ids}")
for r in rows:
    print(f"    {r['l.LineId']}: {r['l.Name']}")

# Step 2: Find work orders on those lines
print(f"\n[Step 2] Find work orders on lines {line_ids}")
ids_str = ", ".join(f'"{x}"' for x in line_ids)
rows = gql(f'MATCH (wo:WorkOrder)-[:Assigned_To]->(l:ProductionLine) WHERE l.LineId IN [{ids_str}] RETURN wo.WorkOrderId, wo.ProductId, l.LineId')
if not rows:
    print("  FAILED — cannot proceed")
    exit(1)
product_ids = list(set(r["wo.ProductId"] for r in rows))
print(f"  ✓ {len(rows)} work orders → {len(product_ids)} unique products: {product_ids}")
for r in rows:
    print(f"    {r['wo.WorkOrderId']}: Product={r['wo.ProductId']} on Line={r['l.LineId']}")

# Step 3: Find sales order lines for those products (uses ESCAPED `Product`)
print(f"\n[Step 3] Find sales order lines for products {product_ids}")
ids_str = ", ".join(f'"{x}"' for x in product_ids)
rows = gql(f'MATCH (sol:SalesOrderLine)-[:For_Product]->(p:`Product`) WHERE p.ProductId IN [{ids_str}] RETURN sol.LineId, sol.OrderId, sol.LineTotal, p.ProductId')
if not rows:
    print("  FAILED — cannot proceed")
    exit(1)
order_ids = list(set(r["sol.OrderId"] for r in rows))
total_revenue = sum(r.get("sol.LineTotal", 0) for r in rows)
print(f"  ✓ {len(rows)} order lines → {len(order_ids)} unique orders")
print(f"  Revenue at risk: €{total_revenue:,.2f}")
for r in rows[:5]:
    print(f"    {r['sol.LineId']}: Order={r['sol.OrderId']}, Product={r['p.ProductId']}, €{r.get('sol.LineTotal', 0):,.2f}")
if len(rows) > 5:
    print(f"    ... and {len(rows) - 5} more")

# Step 4: Find sales orders
print(f"\n[Step 4] Find sales orders {order_ids}")
ids_str = ", ".join(f'"{x}"' for x in order_ids)
rows = gql(f'MATCH (so:SalesOrder) WHERE so.OrderId IN [{ids_str}] RETURN so.OrderId, so.CustomerId, so.TotalValue, so.Status')
if not rows:
    print("  FAILED — cannot proceed")
    exit(1)
customer_ids = list(set(r["so.CustomerId"] for r in rows))
print(f"  ✓ {len(rows)} orders → {len(customer_ids)} unique customers: {customer_ids}")
for r in rows:
    print(f"    {r['so.OrderId']}: Customer={r['so.CustomerId']}, €{r.get('so.TotalValue', 0):,.2f}, Status={r.get('so.Status', '?')}")

# Step 5: Find customers
print(f"\n[Step 5] Find customers {customer_ids}")
ids_str = ", ".join(f'"{x}"' for x in customer_ids)
rows = gql(f'MATCH (c:Customer) WHERE c.CustomerId IN [{ids_str}] RETURN c.CustomerId, c.Name, c.PriorityTier, c.Country, c.AnnualRevenue')
if not rows:
    print("  FAILED — cannot proceed")
    exit(1)
print(f"  ✓ {len(rows)} customers found!")
for r in rows:
    print(f"    {r['c.Name']} ({r['c.PriorityTier']}) — {r['c.Country']} — €{r.get('c.AnnualRevenue', 0):,.0f} annual revenue")

# Also test Contains (escaped) for completeness
print(f"\n[BONUS] Test `Contains` relationship (escaped)")
rows = gql('MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) RETURN so.OrderId, sol.LineId LIMIT 5')
if rows:
    print(f"  ✓ `Contains` relationship works: {len(rows)} rows")
else:
    print(f"  ✗ `Contains` still failing")

# Summary
print("\n" + "=" * 60)
print("VALIDATION RESULT: ALL STEPS PASSED ✓")
print("=" * 60)
print(f"\nAachen plant products: {product_ids}")
print(f"Revenue at risk: €{total_revenue:,.2f}")
print(f"Affected customers ({len(customer_ids)}):")
for r in rows if rows else []:
    pass
# Re-query for clean summary
cust_rows = gql(f'MATCH (c:Customer) WHERE c.CustomerId IN [{", ".join(f"{chr(34)}{x}{chr(34)}" for x in customer_ids)}] RETURN c.Name, c.PriorityTier')
if cust_rows:
    for r in cust_rows:
        print(f"  - {r['c.Name']} ({r['c.PriorityTier']})")
