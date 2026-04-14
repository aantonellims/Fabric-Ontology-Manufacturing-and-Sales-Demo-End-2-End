"""Explore V2 Graph Model schema: list all node labels and edge types."""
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


# Try to list all relationship types by querying each possible name
print("=== Testing All Relationship Names ===\n")

# Note: GQL syntax uses -[:RelType]->
# Some ontology systems name relationships differently than the JSON filenames
relationship_tests = [
    # V1 manufacturing relationships
    ("Has_Line", "MATCH (a)-[:Has_Line]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Has_Equipment", "MATCH (a)-[:Has_Equipment]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Has_Sensor", "MATCH (a)-[:Has_Sensor]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Assigned_To", "MATCH (a)-[:Assigned_To]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Produces", "MATCH (a)-[:Produces]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    # V2 sales relationships
    ("Places", "MATCH (a)-[:Places]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Contains", "MATCH (a)-[:Contains]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("For_Product", "MATCH (a)-[:For_Product]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Shipped_Via", "MATCH (a)-[:Shipped_Via]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Departs_From", "MATCH (a)-[:Departs_From]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
    ("Carried_By", "MATCH (a)-[:Carried_By]->(b) RETURN labels(a)[0] AS from_type, labels(b)[0] AS to_type LIMIT 1"),
]

for name, query in relationship_tests:
    result = gql(query)
    code = result.get("status", {}).get("code", "error")
    if code == "00000":
        data = result.get("result", {}).get("data", [])
        if data:
            row = data[0]
            print(f"  ✓ {name:20s}  {row.get('from_type', '?')} → {row.get('to_type', '?')}")
        else:
            print(f"  ⚠ {name:20s}  0 rows (relationship exists but no data)")
    else:
        desc = result.get("status", {}).get("description", str(result.get("error", "?")))
        print(f"  ✗ {name:20s}  ERROR: {desc[:100]}")

# Also try the specific failing queries with more detail
print("\n=== Detailed Error Analysis for Failing Queries ===\n")

failing_queries = [
    ("Produces (wo→prod)", "MATCH (wo:WorkOrder)-[:Produces]->(prod:Product) RETURN wo.WorkOrderId, prod.ProductId LIMIT 3"),
    ("For_Product (sol→prod)", "MATCH (sol:SalesOrderLine)-[:For_Product]->(prod:Product) RETURN sol.LineId, prod.ProductId LIMIT 3"),
    ("Contains (so→sol)", "MATCH (so:SalesOrder)-[:Contains]->(sol:SalesOrderLine) RETURN so.OrderId, sol.LineId LIMIT 3"),
]

for label, query in failing_queries:
    print(f"Query: {query}")
    result = gql(query)
    print(f"  Full response: {json.dumps(result, indent=2)[:500]}")
    print()

# Try alternative relationship names (some systems use different conventions)
print("=== Trying Alternative Relationship Names ===\n")
alt_names = [
    # Maybe without underscores
    ("ForProduct", "MATCH (sol:SalesOrderLine)-[:ForProduct]->(prod:Product) RETURN sol.LineId LIMIT 1"),
    ("for_product", "MATCH (sol:SalesOrderLine)-[:for_product]->(prod:Product) RETURN sol.LineId LIMIT 1"),
    # Maybe any edge type works
    ("ANY edge from WorkOrder", "MATCH (wo:WorkOrder)-[r]->(x) RETURN type(r) AS rel_type, labels(x)[0] AS target LIMIT 10"),
    ("ANY edge from SalesOrderLine", "MATCH (sol:SalesOrderLine)-[r]->(x) RETURN type(r) AS rel_type, labels(x)[0] AS target LIMIT 10"),
    ("ANY edge from SalesOrder", "MATCH (so:SalesOrder)-[r]->(x) RETURN type(r) AS rel_type, labels(x)[0] AS target LIMIT 10"),
    ("ANY edge TO Product", "MATCH (x)-[r]->(p:Product) RETURN type(r) AS rel_type, labels(x)[0] AS source LIMIT 10"),
]

for label, query in alt_names:
    result = gql(query)
    code = result.get("status", {}).get("code", "error")
    if code == "00000":
        data = result.get("result", {}).get("data", [])
        print(f"  ✓ {label}: {len(data)} rows")
        for row in data[:5]:
            print(f"    {row}")
    else:
        desc = result.get("status", {}).get("description", "")
        print(f"  ✗ {label}: {desc[:100]}")
    print()
