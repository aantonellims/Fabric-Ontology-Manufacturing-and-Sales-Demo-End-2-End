"""Test GQL with backtick-escaped reserved words."""
import json, urllib.request
from azure.identity import DefaultAzureCredential

token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws = "e66952f9-431f-45db-bfd4-56e31413ffd9"
gm_id = "c8e537c4-f29a-40f7-a734-b39f77ac2389"
url = f"https://api.fabric.microsoft.com/v1/workspaces/{ws}/GraphModels/{gm_id}/executeQuery?preview=true"
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

queries = [
    ("Product with backticks", "MATCH (pr:`Product`) RETURN pr.Name LIMIT 3"),
    ("Product unescaped", "MATCH (pr:Product) RETURN pr.Name LIMIT 3"),
    ("Contains with backticks", "MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) RETURN so.OrderId, sol.LineId LIMIT 3"),
    ("For_Product with backticks", "MATCH (sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) RETURN sol.LineId, pr.Name LIMIT 3"),
    ("Has_Line with backticks", "MATCH (p:Plant)-[:`Has_Line`]->(l:ProductionLine) RETURN p.Name, l.Name LIMIT 3"),
]

for label, q in queries:
    body = json.dumps({"query": q}).encode()
    req = urllib.request.Request(url, data=body, headers=h, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=60)
        result = json.loads(resp.read())
        data = result.get("result", {}).get("data", [])
        if result.get("status", {}).get("code") == "00000":
            print(f"OK ({len(data)}): {label}")
            for row in data[:2]:
                print(f"  {row}")
        else:
            cause = result.get("status", {}).get("cause", {}).get("description", "")
            print(f"ERR: {label}: {cause[:200]}")
    except Exception as ex:
        print(f"EX: {label} -> {ex}")
