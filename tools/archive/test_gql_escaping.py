"""Test GQL queries with escaped reserved words (Product, Contains)."""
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
        return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        return {"error": f"HTTP {exc.code}: {err[:300]}"}


print("=== Testing Reserved Word Escaping ===\n")

# The GQL standard uses backticks for identifier escaping
tests = [
    # Test Product with backticks
    ("Product (no escape)", "MATCH (p:Product) RETURN p.ProductId, p.Name LIMIT 3"),
    ("Product (backtick)", "MATCH (p:`Product`) RETURN p.ProductId, p.Name LIMIT 3"),
    
    # Test Contains with backticks  
    ("Contains (no escape)", "MATCH (so:SalesOrder)-[:Contains]->(sol:SalesOrderLine) RETURN so.OrderId LIMIT 3"),
    ("Contains (backtick)", "MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) RETURN so.OrderId LIMIT 3"),
    
    # Test combined: both Product and Contains escaped
    ("Both escaped", "MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:For_Product]->(p:`Product`) RETURN so.OrderId, p.Name LIMIT 3"),
    
    # Test Produces -> Product  
    ("Produces→Product esc", "MATCH (wo:WorkOrder)-[:Produces]->(p:`Product`) RETURN wo.WorkOrderId, p.Name LIMIT 3"),
    
    # Test For_Product -> Product
    ("For_Product→Product esc", "MATCH (sol:SalesOrderLine)-[:For_Product]->(p:`Product`) RETURN sol.LineId, p.ProductId LIMIT 3"),
    
    # Test the FULL cross-domain path Step 2: WorkOrder→Product (Produces)
    ("Step2: WO on Aachen lines→Product",
     "MATCH (wo:WorkOrder)-[:Assigned_To]->(l:ProductionLine) WHERE l.LineId IN ['SG-LN-001','SG-LN-002','SG-LN-003','SG-LN-004'] RETURN wo.ProductId"),

    # Test Step 3: SalesOrderLine→Product (For_Product)
    ("Step3: SOL for Aachen products",
     "MATCH (sol:SalesOrderLine)-[:For_Product]->(p:`Product`) WHERE p.ProductId IN ['SG-PRD-001','SG-PRD-003','SG-PRD-004'] RETURN sol.LineId, sol.OrderId"),
    
    # Test Step 4: SalesOrder by IDs
    ("Step4: Orders from SOLs",
     "MATCH (so:SalesOrder) WHERE so.OrderId IN ['SG-SO-001','SG-SO-002','SG-SO-004'] RETURN so.OrderId, so.CustomerId, so.TotalValue"),

    # Test Step 5: Customer from Orders
    ("Step5: Customers",
     "MATCH (c:Customer) WHERE c.CustomerId IN ['SG-CU-001','SG-CU-002'] RETURN c.Name, c.PriorityTier"),
]

for label, query in tests:
    result = gql(query)
    code = result.get("status", {}).get("code", "error")
    if code == "00000":
        data = result.get("result", {}).get("data", [])
        print(f"✓ {label}: {len(data)} rows")
        for row in data[:5]:
            print(f"  {row}")
    else:
        cause = result.get("status", {}).get("cause", {}).get("description", "")
        desc = result.get("status", {}).get("description", "")
        msg = cause[:150] if cause else desc[:150]
        print(f"✗ {label}: {msg}")
    print()
