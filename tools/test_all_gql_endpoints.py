"""Test all possible GQL/GraphQL endpoints for the V2 ontology."""
import json, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
graph_v2_id = "584e0908-c7ef-4542-9a49-954565ab357d"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

query = 'MATCH (p:Plant) RETURN p.Name LIMIT 3'
graphql_query = '{ plants { items { PlantId Name } } }'

endpoints = [
    ("Graph Model GQL", f"{API}/workspaces/{ws_id}/GraphModels/{graph_v2_id}/executeQuery?preview=true", {"query": query}),
    ("Ontology graphqlapis", f"{API}/workspaces/{ws_id}/graphqlapis/{ont_v2_id}/graphql", {"query": graphql_query}),
    ("Ontology graphql", f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/graphql", {"query": graphql_query}),
    ("Ontology executeQuery", f"{API}/workspaces/{ws_id}/ontologies/{ont_v2_id}/executeQuery?preview=true", {"query": query}),
]

for label, url, body in endpoints:
    print(f"\n{label}")
    print(f"  URL: ...{url.split(ws_id)[1]}")
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req)
        result = json.loads(resp.read())
        code = result.get("status", {}).get("code", "")
        if code == "00000":
            data = result.get("result", {}).get("data", [])
            print(f"  SUCCESS: {len(data)} rows")
            for r in data[:3]:
                print(f"    {r}")
        elif "data" in result:
            for k, v in result["data"].items():
                items = v.get("items", []) if v else []
                print(f"  GraphQL: {len(items)} items")
                for item in items[:3]:
                    print(f"    {item}")
                break
        elif "errors" in result:
            print(f"  GraphQL errors: {json.dumps(result['errors'])[:200]}")
        else:
            print(f"  Response: {json.dumps(result)[:300]}")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        print(f"  HTTP {exc.code}: {err[:200]}")
