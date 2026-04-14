"""Test: push full V2 definition (V1 base + all V2 additions) to see exact error."""
import json, base64, time, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v2_id = "8530db49-2487-47f9-8f63-902d85e99557"

CONFIG = json.load(open("ontologies/SaintGobain/config.json"))


def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()


def inject(text):
    return (text
        .replace("__WORKSPACE_ID__", CONFIG["workspace"]["id"])
        .replace("__LAKEHOUSE_ID__", CONFIG["lakehouse"]["id"])
        .replace("__EVENTHOUSE_ID__", CONFIG["eventhouse"]["id"])
        .replace("__KQL_QUERY_URI__", CONFIG["kqlDatabase"]["queryServiceUri"])
        .replace("__KQL_DB_NAME__", CONFIG["kqlDatabase"]["name"]))


def load_json_dir(directory):
    results = []
    if not directory.exists():
        return results
    for f in sorted(directory.glob("*.json")):
        results.append(json.loads(inject(f.read_text(encoding="utf-8"))))
    return results


def push_def(parts):
    body = json.dumps({"definition": {"parts": parts}}).encode()
    req = urllib.request.Request(
        f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/updateDefinition",
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "5"))
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
        ra = int(e.headers.get("Retry-After", "5"))
        if e.code != 202:
            return f"HTTP {e.code}: {e.read().decode()[:500]}"

    if loc:
        time.sleep(ra)
        for _ in range(30):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            data = json.loads(urllib.request.urlopen(poll).read())
            status = data.get("status", "")
            if status == "Succeeded":
                return "SUCCESS"
            if status == "Failed":
                return f"FAILED: {json.dumps(data.get('error', {}))}"
            time.sleep(5)
    return "TIMEOUT"


def get_current_def():
    req = urllib.request.Request(
        f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/getDefinition",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
        raw = resp.read()
        loc = resp.headers.get("Location", "")
        ra = int(resp.headers.get("Retry-After", "10"))
        if resp.status == 202 or loc:
            time.sleep(ra)
            for _ in range(20):
                poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
                data = json.loads(urllib.request.urlopen(poll).read())
                if data.get("status") == "Succeeded":
                    rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                    return json.loads(urllib.request.urlopen(rreq).read())
                time.sleep(5)
        return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        if e.code == 202:
            loc = e.headers.get("Location", "")
            ra = int(e.headers.get("Retry-After", "10"))
            time.sleep(ra)
            for _ in range(20):
                poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
                data = json.loads(urllib.request.urlopen(poll).read())
                if data.get("status") == "Succeeded":
                    rreq = urllib.request.Request(loc + "/result", headers={"Authorization": f"Bearer {token}"})
                    return json.loads(urllib.request.urlopen(rreq).read())
                time.sleep(5)
        raise


ONTOLOGY_V2 = Path("ontologies/SaintGobain/ontology-v2")

# Get current definition (V1 base + Customer we added)
print("Getting current definition...")
current = get_current_def()
base_parts = current["definition"]["parts"]
print(f"Current: {len(base_parts)} parts")

# Load V2 additions
new_ets = ["sales-order", "sales-order-line", "shipment", "truck"]
new_nts = ["sales-order", "sales-order-line", "shipment", "truck", "customer"]
new_rels = ["places", "contains", "shipped-via", "for-product", "departs-from", "carried-by"]
new_ctxs = load_json_dir(ONTOLOGY_V2 / "contextualizations")
truck_ts = json.loads(inject((ONTOLOGY_V2 / "bindings" / "timeseries" / "truck.json").read_text()))

# Add entities one by one with their bindings
for et_name in new_ets:
    print(f"\n--- Adding {et_name} entity + NTS binding ---")
    et = json.loads(inject((ONTOLOGY_V2 / "entity-types" / f"{et_name}.json").read_text()))
    nts = json.loads(inject((ONTOLOGY_V2 / "bindings" / "nontimeseries" / f"{et_name}.json").read_text()))
    
    test_parts = list(base_parts)
    test_parts.append({
        "path": f"EntityTypes/{et['id']}/definition.json",
        "payload": b64(et),
        "payloadType": "InlineBase64",
    })
    binding_payload = {k: v for k, v in nts.items() if k != "entityTypeId"}
    test_parts.append({
        "path": f"EntityTypes/{et['id']}/DataBindings/{nts['id']}.json",
        "payload": b64(binding_payload),
        "payloadType": "InlineBase64",
    })
    
    result = push_def(test_parts)
    print(f"Result: {result}")
    
    if "SUCCESS" in result:
        # Update base_parts for next iteration
        print("  Getting updated definition...")
        current = get_current_def()
        base_parts = current["definition"]["parts"]
        print(f"  Now: {len(base_parts)} parts")
    else:
        print(f"  STOPPED at {et_name}")
        break

# Add Customer NTS binding
print("\n--- Adding Customer NTS binding ---")
cust_nts = json.loads(inject((ONTOLOGY_V2 / "bindings" / "nontimeseries" / "customer.json").read_text()))
test_parts = list(base_parts)
# Find customer entity ID in current definition
cust_et_id = None
for p in base_parts:
    if "Customer" in str(p.get("path", "")):
        path_parts = p["path"].split("/")
        if len(path_parts) >= 2:
            cust_et_id = path_parts[1]
            break
if cust_et_id:
    binding_payload = {k: v for k, v in cust_nts.items() if k != "entityTypeId"}
    test_parts.append({
        "path": f"EntityTypes/{cust_et_id}/DataBindings/{cust_nts['id']}.json",
        "payload": b64(binding_payload),
        "payloadType": "InlineBase64",
    })
    result = push_def(test_parts)
    print(f"Result: {result}")
    if "SUCCESS" in result:
        current = get_current_def()
        base_parts = current["definition"]["parts"]

# Add Truck TS binding
print("\n--- Adding Truck TS binding ---")
test_parts = list(base_parts)
truck_et_id = None
for p in base_parts:
    payload_decoded = json.loads(base64.b64decode(p["payload"]).decode()) if p.get("payload") else {}
    if payload_decoded.get("name") == "Truck":
        truck_et_id = payload_decoded.get("id")
        break
if truck_et_id:
    ts_payload = {k: v for k, v in truck_ts.items() if k != "entityTypeId"}
    test_parts.append({
        "path": f"EntityTypes/{truck_et_id}/DataBindings/{truck_ts['id']}.json",
        "payload": b64(ts_payload),
        "payloadType": "InlineBase64",
    })
    result = push_def(test_parts)
    print(f"Result: {result}")
    if "SUCCESS" in result:
        current = get_current_def()
        base_parts = current["definition"]["parts"]

# Add relationships one by one
for rel_name in new_rels:
    print(f"\n--- Adding {rel_name} relationship ---")
    rel = json.loads(inject((ONTOLOGY_V2 / "relationships" / f"{rel_name}.json").read_text()))
    
    test_parts = list(base_parts)
    test_parts.append({
        "path": f"RelationshipTypes/{rel['id']}/definition.json",
        "payload": b64(rel),
        "payloadType": "InlineBase64",
    })
    
    result = push_def(test_parts)
    print(f"Result: {result}")
    
    if "SUCCESS" in result:
        current = get_current_def()
        base_parts = current["definition"]["parts"]
    else:
        print(f"  STOPPED at {rel_name}")
        break

# Add contextualizations
for ctx in new_ctxs:
    rel_id = ctx.get("relationshipTypeId")
    if not rel_id:
        continue
    # Check if this is a V2 contextualization (not already in base)
    already = any(f"Contextualizations/{ctx['id']}" in p.get("path", "") for p in base_parts)
    if already:
        continue
    
    print(f"\n--- Adding contextualization {ctx['id']} for rel {rel_id} ---")
    ctx_payload = {k: v for k, v in ctx.items() if k != "relationshipTypeId"}
    
    test_parts = list(base_parts)
    test_parts.append({
        "path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx['id']}.json",
        "payload": b64(ctx_payload),
        "payloadType": "InlineBase64",
    })
    
    result = push_def(test_parts)
    print(f"Result: {result}")
    
    if "SUCCESS" in result:
        current = get_current_def()
        base_parts = current["definition"]["parts"]
    else:
        # Show what the contextualization looks like
        print(f"  Contextualization payload: {json.dumps(ctx_payload, indent=2)}")
        print(f"  STOPPED at contextualization for rel {rel_id}")
        break

print(f"\n=== Final: {len(base_parts)} parts ===")
