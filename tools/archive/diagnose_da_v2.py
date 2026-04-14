"""Comprehensive V2 ontology + Data Agent diagnostic.

Tests:
1. V2 ontology item exists and has correct graph model
2. GQL queries against V2 graph model (correct endpoint)
3. V2 Data Agent definition is well-formed  
4. DIM_WORKORDER Lakehouse table exists with correct columns
5. Cross-domain traversal path integrity
"""
import json
import base64
import time
import urllib.request
import urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
da_v2_id = config["dataAgentV2"]["id"]
lh_id = config["lakehouse"]["id"]
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def api_get(url):
    req = urllib.request.Request(url, headers=h)
    try:
        resp = urllib.request.urlopen(req)
        return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  GET {url.split(ws_id)[1] if ws_id in url else url}: HTTP {exc.code}: {err[:300]}")
        return None


def api_post(url, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  POST: HTTP {exc.code}: {err[:400]}")
        return None


def lro_post(url, body=None):
    data = json.dumps(body or {}).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        raw = resp.read()
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "5"))
        if resp.status == 202 and loc:
            time.sleep(ra)
            for _ in range(20):
                op = json.loads(urllib.request.urlopen(urllib.request.Request(loc, headers=h)).read())
                if op.get("status") == "Succeeded":
                    try:
                        return json.loads(urllib.request.urlopen(
                            urllib.request.Request(loc + "/result", headers=h)).read())
                    except Exception:
                        return op
                if op.get("status") == "Failed":
                    return op
                time.sleep(5)
        return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        if exc.code == 202:
            loc = exc.headers.get("Location", "")
            ra = int(exc.headers.get("Retry-After", "5"))
            if loc:
                time.sleep(ra)
                for _ in range(20):
                    op = json.loads(urllib.request.urlopen(
                        urllib.request.Request(loc, headers=h)).read())
                    if op.get("status") == "Succeeded":
                        try:
                            return json.loads(urllib.request.urlopen(
                                urllib.request.Request(loc + "/result", headers=h)).read())
                        except Exception:
                            return op
                    if op.get("status") == "Failed":
                        return op
                    time.sleep(5)
            return {}
        print(f"  LRO POST: HTTP {exc.code}: {err[:300]}")
        return None


# ═══════════════════════════════════════════════════════════
print("=" * 60)
print("DIAGNOSTIC: V2 Ontology + Data Agent")
print("=" * 60)

# 1. V2 Ontology Item
print("\n[1] V2 Ontology Item")
ont_item = api_get(f"{API}/workspaces/{ws_id}/items/{ont_v2_id}")
if ont_item:
    print(f"  Name: {ont_item.get('displayName')}")
    print(f"  Type: {ont_item.get('type')}")
    print(f"  ID:   {ont_item.get('id')}")

# 2. V2 Graph Model (auto-created by Ontology)
print("\n[2] V2 Graph Model")
graph_v2_id = "c0fed42a-2160-4d55-b1e2-2a24770dd0d7"  # from workspace listing
graph_item = api_get(f"{API}/workspaces/{ws_id}/items/{graph_v2_id}")
if graph_item:
    print(f"  Name: {graph_item.get('displayName')}")
    print(f"  Type: {graph_item.get('type')}")

# 3. Test GQL on V2 Graph Model (Cypher-like syntax)
print("\n[3] GQL Queries via V2 Graph Model")
gql_url = f"{API}/workspaces/{ws_id}/GraphModels/{graph_v2_id}/executeQuery?preview=true"

queries = [
    ("Plants", "MATCH (p:Plant) RETURN p.PlantId, p.Name LIMIT 5"),
    ("Customers", "MATCH (c:Customer) RETURN c.CustomerId, c.Name, c.PriorityTier LIMIT 5"),
    ("WorkOrders", "MATCH (wo:WorkOrder) RETURN wo.WorkOrderId, wo.ProductId, wo.LineId, wo.Status LIMIT 5"),
    ("Plant→Lines", "MATCH (p:Plant)-[:Has_Line]->(l:ProductionLine) WHERE p.Name = 'Saint-Gobain Aachen Flat Glass' RETURN l.LineId, l.Name"),
    ("WorkOrder→Line (Assigned_To)", "MATCH (wo:WorkOrder)-[:Assigned_To]->(l:ProductionLine) RETURN wo.WorkOrderId, l.LineId, l.Name LIMIT 5"),
    ("WorkOrder→Product (Produces)", "MATCH (wo:WorkOrder)-[:Produces]->(prod:Product) RETURN wo.WorkOrderId, prod.ProductId, prod.Name LIMIT 5"),
    ("SalesOrderLine→Product (For_Product)", "MATCH (sol:SalesOrderLine)-[:For_Product]->(prod:Product) RETURN sol.LineId, prod.ProductId, prod.Name LIMIT 5"),
    ("SalesOrder→SalesOrderLine (Contains)", "MATCH (so:SalesOrder)-[:Contains]->(sol:SalesOrderLine) RETURN so.OrderId, sol.LineId, sol.ProductId LIMIT 5"),
    ("Customer→SalesOrder (Places)", "MATCH (c:Customer)-[:Places]->(so:SalesOrder) RETURN c.Name, so.OrderId, so.TotalValue LIMIT 5"),
]

for label, query in queries:
    result = api_post(gql_url, {"query": query})
    if result:
        status_code = result.get("status", {}).get("code", "?")
        if status_code == "00000":
            data = result.get("result", {}).get("data", [])
            print(f"  ✓ {label}: {len(data)} rows")
            for row in data[:3]:
                print(f"    {row}")
        else:
            desc = result.get("status", {}).get("description", "?")
            print(f"  ✗ {label}: {status_code} — {desc[:200]}")
    else:
        print(f"  ✗ {label}: No response (API error above)")

# 4. Test V2 GraphQL API (alternative endpoint used by Data Agent)
print("\n[4] GraphQL API via V2 Ontology (Data Agent path)")
graphql_url = f"{API}/workspaces/{ws_id}/graphqlapis/{ont_v2_id}/graphql"
gql_queries = [
    ("Plants (GraphQL)", '{ plants { items { PlantId Name } } }'),
    ("Customers (GraphQL)", '{ customers { items { CustomerId Name PriorityTier } } }'),
    ("WorkOrders (GraphQL)", '{ workOrders { items { WorkOrderId ProductId LineId Status } } }'),
]

for label, query in gql_queries:
    result = api_post(graphql_url, {"query": query})
    if result:
        if "errors" in result:
            print(f"  ✗ {label}: {json.dumps(result['errors'])[:300]}")
        elif "data" in result:
            # Find first non-null key
            for k, v in result["data"].items():
                items = v.get("items", []) if v else []
                print(f"  ✓ {label}: {len(items)} items")
                for item in items[:3]:
                    print(f"    {item}")
                break
        else:
            print(f"  ? {label}: {json.dumps(result)[:200]}")
    else:
        print(f"  ✗ {label}: No response")

# 5. Lakehouse tables check
print("\n[5] Lakehouse Tables")
tables_url = f"{API}/workspaces/{ws_id}/lakehouses/{lh_id}/tables"
tables = api_get(tables_url)
if tables:
    critical_tables = ["DIM_WORKORDER", "DIM_PLANT", "DIM_LINE", "DIM_PRODUCT",
                       "DIM_CUSTOMER", "FACT_SALES_ORDER", "FACT_SALES_ORDER_LINE", "FACT_SHIPMENT"]
    found = {t.get("name") for t in tables.get("data", [])}
    for tn in critical_tables:
        status = "✓" if tn in found else "✗ MISSING"
        print(f"  {status} {tn}")
    extra = found - set(critical_tables)
    if extra:
        print(f"  Other tables: {', '.join(sorted(extra))}")

# 6. Data Agent V2 definition - decode instructions
print("\n[6] Data Agent V2 — Instructions Check")
defn = lro_post(f"{API}/workspaces/{ws_id}/dataAgents/{da_v2_id}/getDefinition")
if defn:
    parts = defn.get("definition", {}).get("parts", [])
    for p in parts:
        path = p.get("path", "")
        if "stage_config" in path and "published" in path:
            payload = json.loads(base64.b64decode(p["payload"]))
            instructions = payload.get("aiInstructions", "")
            print(f"  Published instructions length: {len(instructions)} chars")
            # Check key patterns
            checks = [
                ("PATTERN C (Plant→Customers)", "PATTERN C"),
                ("Single-hop rule", "SINGLE-HOP"),
                ("WorkOrder entity", "WorkOrder"),
                ("Cross-domain traversal", "cross-domain"),
                ("DIM_WORKORDER reference", "DIM_WORKORDER"),
            ]
            for clabel, marker in checks:
                found = marker.lower() in instructions.lower()
                status = "✓" if found else "✗"
                print(f"  {status} {clabel}")
        if "datasource" in path and "published" in path:
            payload = json.loads(base64.b64decode(p["payload"]))
            artifact_id = payload.get("artifactId", "?")
            ws_ref = payload.get("workspaceId", "?")
            dtype = payload.get("type", "?")
            print(f"\n  Datasource: type={dtype}, artifactId={artifact_id}")
            print(f"  Points to correct V2 ontology: {'✓' if artifact_id == ont_v2_id else '✗ MISMATCH'}")

print("\n" + "=" * 60)
print("DIAGNOSTIC COMPLETE")
print("=" * 60)
