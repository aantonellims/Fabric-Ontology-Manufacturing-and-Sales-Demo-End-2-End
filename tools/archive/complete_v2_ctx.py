"""Add remaining 4 contextualizations with corrected key bindings."""
import json, base64, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v2_id = "8530db49-2487-47f9-8f63-902d85e99557"

CONFIG = json.load(open("ontologies/SaintGobain/config.json"))


def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()


def push_def(parts, label=""):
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
            print(f"  ✗ {label}: HTTP {e.code}: {e.read().decode()[:500]}")
            return False

    if loc:
        time.sleep(ra)
        for _ in range(30):
            poll = urllib.request.Request(loc, headers={"Authorization": f"Bearer {token}"})
            data = json.loads(urllib.request.urlopen(poll).read())
            status = data.get("status", "")
            if status == "Succeeded":
                print(f"  ✓ {label}")
                return True
            if status == "Failed":
                print(f"  ✗ {label}: {json.dumps(data.get('error', {}))}")
                return False
            time.sleep(5)
    return False


def get_current_def():
    req = urllib.request.Request(
        f"{API}/workspaces/{ws_id}/ontologies/{v2_id}/getDefinition",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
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
        return json.loads(resp.read())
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


# Entity ID parts (keys):
# SalesOrderLine: entityIdPart = 201000000000020 (LineId)
# SalesOrder: entityIdPart = 201000000000010 (OrderId)
# Shipment: entityIdPart = 201000000000030 (ShipmentId)
# Customer: entityIdPart = 201000000000001 (CustomerId)
# Truck: entityIdPart = 201000000000040 (TruckId)
# Product (deployed): entityIdPart = 521093514768001 (ProductId)
# Plant (deployed): entityIdPart = 296482030633001 (PlantId)

# Pattern: sourceKeyRefBindings.targetPropertyId = source entity's entityIdPart
#          targetKeyRefBindings.targetPropertyId = target entity's entityIdPart
#          Table = the table that has BOTH the source key and the FK

ws = CONFIG["workspace"]["id"]
lh = CONFIG["lakehouse"]["id"]

remaining_ctxs = [
    # for-product: SalesOrderLine -> Product
    # Table: FACT_SALES_ORDER_LINE has LineId (source key) and ProductId (FK to Product)
    {
        "id": "c1000007-0000-0000-0000-000000000003",
        "rel_id": "301000000000003",
        "label": "for-product ctx",
        "payload": {
            "id": "c1000007-0000-0000-0000-000000000003",
            "dataBindingTable": {
                "workspaceId": ws, "itemId": lh,
                "sourceTableName": "FACT_SALES_ORDER_LINE",
                "sourceSchema": "dbo", "sourceType": "LakehouseTable"
            },
            "sourceKeyRefBindings": [
                {"sourceColumnName": "LineId", "targetPropertyId": "201000000000020"}  # SalesOrderLine's entityIdPart
            ],
            "targetKeyRefBindings": [
                {"sourceColumnName": "ProductId", "targetPropertyId": "521093514768001"}  # Product's entityIdPart (deployed)
            ],
        }
    },
    # shipped-via: SalesOrder -> Shipment
    # Table: FACT_SHIPMENT has OrderId (FK to source) and ShipmentId (target key)
    {
        "id": "c1000007-0000-0000-0000-000000000004",
        "rel_id": "301000000000004",
        "label": "shipped-via ctx",
        "payload": {
            "id": "c1000007-0000-0000-0000-000000000004",
            "dataBindingTable": {
                "workspaceId": ws, "itemId": lh,
                "sourceTableName": "FACT_SHIPMENT",
                "sourceSchema": "dbo", "sourceType": "LakehouseTable"
            },
            "sourceKeyRefBindings": [
                {"sourceColumnName": "OrderId", "targetPropertyId": "201000000000010"}  # SalesOrder's entityIdPart
            ],
            "targetKeyRefBindings": [
                {"sourceColumnName": "ShipmentId", "targetPropertyId": "201000000000030"}  # Shipment's entityIdPart
            ],
        }
    },
    # departs-from: Shipment -> Plant
    # Table: FACT_SHIPMENT has ShipmentId (source key) and OriginPlantId (FK to Plant)
    {
        "id": "c1000007-0000-0000-0000-000000000005",
        "rel_id": "301000000000005",
        "label": "departs-from ctx",
        "payload": {
            "id": "c1000007-0000-0000-0000-000000000005",
            "dataBindingTable": {
                "workspaceId": ws, "itemId": lh,
                "sourceTableName": "FACT_SHIPMENT",
                "sourceSchema": "dbo", "sourceType": "LakehouseTable"
            },
            "sourceKeyRefBindings": [
                {"sourceColumnName": "ShipmentId", "targetPropertyId": "201000000000030"}  # Shipment's entityIdPart
            ],
            "targetKeyRefBindings": [
                {"sourceColumnName": "OriginPlantId", "targetPropertyId": "296482030633001"}  # Plant's entityIdPart (deployed)
            ],
        }
    },
    # carried-by: Shipment -> Truck
    # Table: FACT_SHIPMENT has ShipmentId (source key) and TruckId (FK to Truck)
    {
        "id": "c1000007-0000-0000-0000-000000000006",
        "rel_id": "301000000000006",
        "label": "carried-by ctx",
        "payload": {
            "id": "c1000007-0000-0000-0000-000000000006",
            "dataBindingTable": {
                "workspaceId": ws, "itemId": lh,
                "sourceTableName": "FACT_SHIPMENT",
                "sourceSchema": "dbo", "sourceType": "LakehouseTable"
            },
            "sourceKeyRefBindings": [
                {"sourceColumnName": "ShipmentId", "targetPropertyId": "201000000000030"}  # Shipment's entityIdPart
            ],
            "targetKeyRefBindings": [
                {"sourceColumnName": "TruckId", "targetPropertyId": "201000000000040"}  # Truck's entityIdPart
            ],
        }
    },
]

print("Getting current V2 definition...")
current = get_current_def()
base_parts = current["definition"]["parts"]
print(f"Current: {len(base_parts)} parts")

for ctx in remaining_ctxs:
    rel_id = ctx["rel_id"]
    ctx_id = ctx["id"]
    label = ctx["label"]
    payload = ctx["payload"]
    
    print(f"\nAdding {label}")
    test_parts = list(base_parts)
    test_parts.append({
        "path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx_id}.json",
        "payload": b64(payload),
        "payloadType": "InlineBase64",
    })
    if push_def(test_parts, label):
        current = get_current_def()
        base_parts = current["definition"]["parts"]
    else:
        print(f"  Payload: {json.dumps(payload, indent=2)}")
        break

# Final count
et_count = sum(1 for p in base_parts if p["path"].startswith("EntityTypes/") and p["path"].endswith("/definition.json"))
rel_count = sum(1 for p in base_parts if p["path"].startswith("RelationshipTypes/") and p["path"].endswith("/definition.json"))
ctx_count = sum(1 for p in base_parts if "Contextualizations/" in p["path"])
bind_count = sum(1 for p in base_parts if "DataBindings/" in p["path"])
print(f"\n=== V2 Ontology Final ===")
print(f"Total parts: {len(base_parts)}")
print(f"Entity types: {et_count}")
print(f"Relationships: {rel_count}")
print(f"Data bindings: {bind_count}")
print(f"Contextualizations: {ctx_count}")
