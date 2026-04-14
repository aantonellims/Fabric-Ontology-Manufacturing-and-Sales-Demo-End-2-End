"""Complete V2 ontology: add remaining relationships and contextualizations.

The V2 ontology (8530db49) already has:
- All 11 entity types (6 V1 deployed + 5 V2 new) 
- All NTS/TS bindings
- 3 V2 relationships: Places, Contains, Shipped_Via

Still needed:
- for-product: SalesOrderLine -> Product (deployed ID: 521093514768)
- departs-from: Shipment -> Plant (deployed ID: 296482030633)
- carried-by: Shipment -> Truck (V2 ID: 101000000000005, should work)
- 6 V2 contextualizations (for all 6 new relationships)
"""
import json, base64, time, urllib.request, urllib.error
from pathlib import Path
from azure.identity import DefaultAzureCredential

API = "https://api.fabric.microsoft.com/v1"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
ws_id = "e66952f9-431f-45db-bfd4-56e31413ffd9"
v2_id = "8530db49-2487-47f9-8f63-902d85e99557"

CONFIG = json.load(open("ontologies/SaintGobain/config.json"))
ONTOLOGY_V2 = Path("ontologies/SaintGobain/ontology-v2")


def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()


def inject(text):
    return (text
        .replace("__WORKSPACE_ID__", CONFIG["workspace"]["id"])
        .replace("__LAKEHOUSE_ID__", CONFIG["lakehouse"]["id"])
        .replace("__EVENTHOUSE_ID__", CONFIG["eventhouse"]["id"])
        .replace("__KQL_QUERY_URI__", CONFIG["kqlDatabase"]["queryServiceUri"])
        .replace("__KQL_DB_NAME__", CONFIG["kqlDatabase"]["name"]))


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
            msg = f"HTTP {e.code}: {e.read().decode()[:500]}"
            print(f"  FAILED ({label}): {msg}")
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
                err = json.dumps(data.get("error", {}))
                print(f"  ✗ {label}: {err}")
                return False
            time.sleep(5)
    print(f"  ? {label}: timeout")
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


# V1 file ID -> deployed ID mapping (from getDefinition dump)
V1_ENTITY_MAP = {
    "100998852136471": "296482030633",     # Plant
    "100574843316222": "227205227397",     # ProductionLine
    "100794301353199": "278359882408",     # Equipment
    "100381561283044": "852218420047",     # Sensor
    "100660193859420": "521093514768",     # Product
    "100595935889013": "335473340519",     # WorkOrder
}

V1_REL_MAP = {
    "300703266301566": "100100100100101",  # Has_Line
    "300420323402787": "100100100100102",  # Has_Equipment
    "300783530338145": "100100100100103",  # Has_Sensor
    "300650771689783": "100100100100104",  # Assigned_To
    "300126196465515": "100100100100105",  # Produces
}

# V1 property ID mappings (from deployed definition)
V1_PROP_MAP = {
    # WorkOrder props
    "200812309560572": "335473340519001",  # WorkOrderId
    "200916554462351": "335473340519004",  # DueDate (index 4)
    # ProductionLine props
    "200685935307707": "227205227397001",  # LineId
}

# Actually, let's build the property map from the V1 dump
v1_dump = json.load(open("tools/v1_definition_dump.json"))
V1_PROP_MAP = {}
for part in v1_dump:
    path = part["path"]
    payload = part["payload"]
    if path.startswith("EntityTypes/") and path.endswith("/definition.json") and payload.get("name"):
        # Build name->deployed_id map for this entity
        for prop in payload.get("properties", []):
            # Map by name: we'll need to find V2 files reference old prop IDs
            pass
        for prop in payload.get("timeseriesProperties", []):
            pass

# Build V1 file-prop-ID to deployed-prop-ID map by matching entity+property names
v1_file_entities = {}
for f in sorted((ONTOLOGY_V2 / "entity-types").glob("*.json")):
    et = json.loads(f.read_text())
    if et["id"] in V1_ENTITY_MAP:  # V1 entity
        v1_file_entities[et["name"]] = et

v1_deployed_entities = {}
for part in v1_dump:
    path = part["path"]
    payload = part["payload"]
    if path.startswith("EntityTypes/") and path.endswith("/definition.json") and payload.get("name"):
        v1_deployed_entities[payload["name"]] = payload

# Build comprehensive property ID map: file_id -> deployed_id
for name in v1_file_entities:
    if name not in v1_deployed_entities:
        continue
    file_et = v1_file_entities[name]
    deployed_et = v1_deployed_entities[name]
    
    # Match properties by name
    file_props = {p["name"]: p["id"] for p in file_et.get("properties", [])}
    deployed_props = {p["name"]: p["id"] for p in deployed_et.get("properties", [])}
    for prop_name in file_props:
        if prop_name in deployed_props:
            V1_PROP_MAP[file_props[prop_name]] = deployed_props[prop_name]
    
    # Match TS properties by name
    file_ts = {p["name"]: p["id"] for p in file_et.get("timeseriesProperties", [])}
    deployed_ts = {p["name"]: p["id"] for p in deployed_et.get("timeseriesProperties", [])}
    for prop_name in file_ts:
        if prop_name in deployed_ts:
            V1_PROP_MAP[file_ts[prop_name]] = deployed_ts[prop_name]

print(f"Built V1 property map: {len(V1_PROP_MAP)} mappings")


def remap_entity_id(eid):
    return V1_ENTITY_MAP.get(str(eid), str(eid))


def remap_rel_id(rid):
    return V1_REL_MAP.get(str(rid), str(rid))


def remap_prop_id(pid):
    return V1_PROP_MAP.get(str(pid), str(pid))


# Get current definition
print("Getting current V2 definition...")
current = get_current_def()
base_parts = current["definition"]["parts"]
print(f"Current: {len(base_parts)} parts")

# Step 1: Add remaining relationships with corrected entity IDs
remaining_rels = {
    "for-product": {
        "namespace": "usertypes",
        "id": "301000000000003",
        "name": "For_Product",
        "namespaceType": "Custom",
        "source": {"entityTypeId": "101000000000003"},       # SalesOrderLine (V2)
        "target": {"entityTypeId": remap_entity_id("100660193859420")},  # Product (V1 deployed)
    },
    "departs-from": {
        "namespace": "usertypes",
        "id": "301000000000005",
        "name": "Departs_From",
        "namespaceType": "Custom",
        "source": {"entityTypeId": "101000000000004"},       # Shipment (V2)
        "target": {"entityTypeId": remap_entity_id("100998852136471")},  # Plant (V1 deployed)
    },
    "carried-by": {
        "namespace": "usertypes",
        "id": "301000000000006",
        "name": "Carried_By",
        "namespaceType": "Custom",
        "source": {"entityTypeId": "101000000000004"},       # Shipment (V2)
        "target": {"entityTypeId": "101000000000005"},        # Truck (V2)
    },
}

for rel_name, rel in remaining_rels.items():
    print(f"\nAdding relationship: {rel_name} ({rel['source']['entityTypeId']} -> {rel['target']['entityTypeId']})")
    test_parts = list(base_parts)
    test_parts.append({
        "path": f"RelationshipTypes/{rel['id']}/definition.json",
        "payload": b64(rel),
        "payloadType": "InlineBase64",
    })
    if push_def(test_parts, rel_name):
        current = get_current_def()
        base_parts = current["definition"]["parts"]
    else:
        print(f"  STOPPED at {rel_name}")
        break

# Step 2: Add V2 contextualizations (only for V2 relationships, not V1)
v2_ctxs = [
    # places: Customer -> SalesOrder
    {
        "id": "c1000007-0000-0000-0000-000000000001",
        "relationshipTypeId": "301000000000001",  # Places
        "dataBindingTable": {
            "workspaceId": CONFIG["workspace"]["id"],
            "itemId": CONFIG["lakehouse"]["id"],
            "sourceTableName": "FACT_SALES_ORDER",
            "sourceSchema": "dbo",
            "sourceType": "LakehouseTable"
        },
        "sourceKeyRefBindings": [{"sourceColumnName": "CustomerId", "targetPropertyId": "201000000000001"}],
        "targetKeyRefBindings": [{"sourceColumnName": "OrderId", "targetPropertyId": "201000000000010"}],
    },
    # contains: SalesOrder -> SalesOrderLine
    {
        "id": "c1000007-0000-0000-0000-000000000002",
        "relationshipTypeId": "301000000000002",  # Contains
        "dataBindingTable": {
            "workspaceId": CONFIG["workspace"]["id"],
            "itemId": CONFIG["lakehouse"]["id"],
            "sourceTableName": "FACT_SALES_ORDER_LINE",
            "sourceSchema": "dbo",
            "sourceType": "LakehouseTable"
        },
        "sourceKeyRefBindings": [{"sourceColumnName": "OrderId", "targetPropertyId": "201000000000010"}],
        "targetKeyRefBindings": [{"sourceColumnName": "LineId", "targetPropertyId": "201000000000020"}],
    },
    # for-product: SalesOrderLine -> Product (deployed V1 property IDs)
    {
        "id": "c1000007-0000-0000-0000-000000000003",
        "relationshipTypeId": "301000000000003",  # For_Product
        "dataBindingTable": {
            "workspaceId": CONFIG["workspace"]["id"],
            "itemId": CONFIG["lakehouse"]["id"],
            "sourceTableName": "FACT_SALES_ORDER_LINE",
            "sourceSchema": "dbo",
            "sourceType": "LakehouseTable"
        },
        "sourceKeyRefBindings": [{"sourceColumnName": "ProductId", "targetPropertyId": "201000000000023"}],
        "targetKeyRefBindings": [{"sourceColumnName": "ProductId", "targetPropertyId": remap_prop_id("200120226987133")}],
    },
    # shipped-via: SalesOrder -> Shipment  
    {
        "id": "c1000007-0000-0000-0000-000000000004",
        "relationshipTypeId": "301000000000004",  # Shipped_Via
        "dataBindingTable": {
            "workspaceId": CONFIG["workspace"]["id"],
            "itemId": CONFIG["lakehouse"]["id"],
            "sourceTableName": "FACT_SHIPMENT",
            "sourceSchema": "dbo",
            "sourceType": "LakehouseTable"
        },
        "sourceKeyRefBindings": [{"sourceColumnName": "OrderId", "targetPropertyId": "201000000000010"}],
        "targetKeyRefBindings": [{"sourceColumnName": "ShipmentId", "targetPropertyId": "201000000000030"}],
    },
    # departs-from: Shipment -> Plant (deployed V1 property IDs)
    {
        "id": "c1000007-0000-0000-0000-000000000005",
        "relationshipTypeId": "301000000000005",  # Departs_From
        "dataBindingTable": {
            "workspaceId": CONFIG["workspace"]["id"],
            "itemId": CONFIG["lakehouse"]["id"],
            "sourceTableName": "FACT_SHIPMENT",
            "sourceSchema": "dbo",
            "sourceType": "LakehouseTable"
        },
        "sourceKeyRefBindings": [{"sourceColumnName": "OriginPlantId", "targetPropertyId": "201000000000033"}],
        "targetKeyRefBindings": [{"sourceColumnName": "PlantId", "targetPropertyId": remap_prop_id("200732558493019")}],
    },
    # carried-by: Shipment -> Truck
    {
        "id": "c1000007-0000-0000-0000-000000000006",
        "relationshipTypeId": "301000000000006",  # Carried_By
        "dataBindingTable": {
            "workspaceId": CONFIG["workspace"]["id"],
            "itemId": CONFIG["lakehouse"]["id"],
            "sourceTableName": "FACT_SHIPMENT",
            "sourceSchema": "dbo",
            "sourceType": "LakehouseTable"
        },
        "sourceKeyRefBindings": [{"sourceColumnName": "TruckId", "targetPropertyId": "201000000000032"}],
        "targetKeyRefBindings": [{"sourceColumnName": "TruckId", "targetPropertyId": "201000000000040"}],
    },
]

for ctx in v2_ctxs:
    rel_id = ctx["relationshipTypeId"]
    ctx_id = ctx["id"]
    ctx_payload = {k: v for k, v in ctx.items() if k != "relationshipTypeId"}
    
    print(f"\nAdding contextualization {ctx_id} for rel {rel_id}")
    test_parts = list(base_parts)
    test_parts.append({
        "path": f"RelationshipTypes/{rel_id}/Contextualizations/{ctx_id}.json",
        "payload": b64(ctx_payload),
        "payloadType": "InlineBase64",
    })
    if push_def(test_parts, f"ctx-{ctx_id[-4:]}"):
        current = get_current_def()
        base_parts = current["definition"]["parts"]
    else:
        print(f"  Payload: {json.dumps(ctx_payload, indent=2)}")
        break

# Save ontology ID to config
CONFIG["ontologyV2"]["id"] = v2_id
with open("ontologies/SaintGobain/config.json", "w") as f:
    json.dump(CONFIG, f, indent=4)
print(f"\nSaved ontologyV2.id = {v2_id} to config.json")

# Summary
et_count = sum(1 for p in base_parts if p["path"].startswith("EntityTypes/") and p["path"].endswith("/definition.json"))
rel_count = sum(1 for p in base_parts if p["path"].startswith("RelationshipTypes/") and p["path"].endswith("/definition.json"))
print(f"\n=== V2 Ontology Complete ===")
print(f"Total parts: {len(base_parts)}")
print(f"Entity types: {et_count}")
print(f"Relationships: {rel_count}")
