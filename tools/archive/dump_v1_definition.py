"""Get V1 ontology definition and dump to JSON for comparison."""
import json, base64, urllib.request
from azure.identity import DefaultAzureCredential

token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws = "e66952f9-431f-45db-bfd4-56e31413ffd9"
ont_id = "72c7c916-df43-40e5-ba7b-833ffd063a71"

url = f"https://api.fabric.microsoft.com/v1/workspaces/{ws}/ontologies/{ont_id}/getDefinition"
req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")

import time as _time
result = None
try:
    resp = urllib.request.urlopen(req)
    raw = resp.read()
    print(f"Direct response: status={resp.status}, len={len(raw)}")
    loc = resp.headers.get("Location", "")
    ra = int(resp.headers.get("Retry-After", "10"))
    if resp.status == 200 and raw:
        result = json.loads(raw)
    elif loc:
        print(f"LRO accepted (200 with Location), polling {loc}...")
        _time.sleep(ra)
        for attempt in range(20):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            presp = urllib.request.urlopen(poll)
            data = json.loads(presp.read())
            status = data.get("status", "")
            if status == "Succeeded":
                # Try /result
                rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                rresp = urllib.request.urlopen(rreq)
                result = json.loads(rresp.read())
                print(f"Got result on attempt {attempt+1}")
                break
            elif status == "Failed":
                print(f"LRO failed: {data.get('error')}")
                exit(1)
            print(f"  Attempt {attempt+1}: status={status}")
            _time.sleep(5)
except urllib.error.HTTPError as e:
    err_body = e.read().decode() if e.fp else ""
    print(f"HTTPError {e.code}")
    if e.code == 202:
        loc = e.headers.get("Location", "")
        ra = int(e.headers.get("Retry-After", "10"))
        print(f"LRO accepted, polling {loc}...")
        _time.sleep(ra)
        for attempt in range(20):
            try:
                # Try both with and without /result suffix
                for suffix in ["/result", ""]:
                    try:
                        poll = urllib.request.Request(loc + suffix, headers={"Authorization": f"Bearer {token}"})
                        resp = urllib.request.urlopen(poll)
                        data = json.loads(resp.read())
                        status = data.get("status", "")
                        if status == "Succeeded" or "definition" in data:
                            result = data
                            print(f"Got result on attempt {attempt+1} (suffix={suffix})")
                            break
                        elif status == "Failed":
                            print(f"LRO failed: {data.get('error')}")
                            exit(1)
                        else:
                            print(f"  Attempt {attempt+1}: status={status}")
                    except urllib.error.HTTPError:
                        continue
                if result:
                    break
                _time.sleep(5)
            except Exception as ex:
                print(f"Poll error: {ex}")
                _time.sleep(5)
    else:
        print(f"Error {e.code}: {e.read().decode()[:500]}")
        exit(1)

if result is None:
    print("Failed to get definition")
    exit(1)

parts = result.get("definition", {}).get("parts", [])
print(f"Total V1 parts: {len(parts)}")
for part in parts:
    path = part["path"]
    payload = json.loads(base64.b64decode(part["payload"]).decode())
    if path.endswith("/definition.json") and path.startswith("EntityTypes/"):
        et_name = payload.get("name", "?")
        ts_props = payload.get("timeseriesProperties", [])
        print(f"\n  ET: {et_name} (id={payload.get('id')}) - {len(payload.get('properties',[]))} props, {len(ts_props)} ts_props")
        print(f"    Keys: {list(payload.keys())}")
        if ts_props:
            print(f"    TS props: {[p['name'] for p in ts_props]}")
    elif "DataBindings/" in path:
        bt = payload.get("dataBindingConfiguration", {}).get("dataBindingType", "?")
        tbl = payload.get("dataBindingConfiguration", {}).get("sourceTableProperties", {}).get("sourceTableName", "?")
        print(f"  Binding: {path} type={bt} table={tbl}")
    elif path.endswith("/definition.json") and path.startswith("RelationshipTypes/"):
        print(f"  Rel: {payload.get('name')} src={payload.get('source',{}).get('entityTypeId')} -> tgt={payload.get('target',{}).get('entityTypeId')}")

# Dump full to file
with open("tools/v1_definition_dump.json", "w") as f:
    decoded = []
    for part in parts:
        decoded.append({"path": part["path"], "payload": json.loads(base64.b64decode(part["payload"]).decode())})
    json.dump(decoded, f, indent=2)
print("\nFull dump saved to tools/v1_definition_dump.json")
