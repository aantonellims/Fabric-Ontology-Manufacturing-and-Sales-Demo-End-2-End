import json, base64, urllib.request, time
from azure.identity import DefaultAzureCredential

try:
    token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
    ws = "e66952f9-431f-45db-bfd4-56e31413ffd9"
    ont_id = "72c7c916-df43-40e5-ba7b-833ffd063a71"
    url = f"https://api.fabric.microsoft.com/v1/workspaces/{ws}/ontologies/{ont_id}/getDefinition"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"}, method="POST")

    result = None
    try:
        resp = urllib.request.urlopen(req)
        result = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 202:
            loc = e.headers.get("Location", "")
            for i in range(20):
                time.sleep(3)
                poll = urllib.request.Request(loc + "/result", headers={"Authorization": "Bearer " + token})
                try:
                    p_resp = urllib.request.urlopen(poll)
                    if p_resp.status == 200:
                        result = json.loads(p_resp.read().decode())
                        break
                except urllib.error.HTTPError as pe:
                    if pe.code != 202: break
    
    if result:
        parts = result.get("definition", {}).get("parts", [])
        print("TOTAL_PARTS: " + str(len(parts)))
        for part in parts:
            p = part["path"]
            obj = json.loads(base64.b64decode(part["payload"]).decode())
            if p.endswith("/definition.json") and p.startswith("EntityTypes/"):
                name = obj.get("name")
                eid = obj.get("id")
                props = len(obj.get("properties", []))
                ts = len(obj.get("timeseriesProperties", []))
                print(f"ET|{name}|{eid}|{props}|{ts}")
                print(f"KEYS|{name}|{list(obj.keys())}")
                if obj.get("timeseriesProperties"):
                    ts_names = [tp["name"] for tp in obj["timeseriesProperties"]]
                    print(f"TS_PROPS|{name}|{ts_names}")
            elif "DataBindings/" in p:
                conf = obj.get("dataBindingConfiguration", {})
                bt = conf.get("dataBindingType")
                tb = conf.get("sourceTableProperties", {}).get("sourceTableName")
                print(f"BINDING|{p}|{bt}|{tb}")
            elif p.endswith("/definition.json") and p.startswith("RelationshipTypes/"):
                name = obj.get("name")
                src = obj.get("source", {}).get("entityTypeId")
                tgt = obj.get("target", {}).get("entityTypeId")
                print(f"REL|{name}|{src}|{tgt}")
except Exception as ex:
    print("ERROR: " + str(ex))
