"""Deploy Data Agent V2 with ontology covering manufacturing + sales & logistics.

Updates the existing Data Agent to point at the V2 ontology which now includes:
  - V1 entities: Plant, ProductionLine, Equipment, Sensor, Product, WorkOrder
  - V2 entities: Customer, SalesOrder, SalesOrderLine, Shipment, Truck

Usage:
    python deploy/deploy_data_agent_v2.py
"""
import base64, json, time, urllib.request, urllib.error
from azure.identity import DefaultAzureCredential

with open("ontologies/SaintGobain/config.json") as f:
    config = json.load(f)

ws_id = config["workspace"]["id"]
ont_v2_id = config["ontologyV2"]["id"]
ont_v2_name = config["ontologyV2"]["name"]
API = "https://api.fabric.microsoft.com/v1"

token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

def b64(obj):
    return base64.b64encode(json.dumps(obj, indent=2).encode()).decode()

def lro_post(url, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            if resp.status == 200: return json.loads(resp.read() or b"{}")
            loc = resp.headers.get("Location",""); ra = int(resp.headers.get("Retry-After","10"))
    except urllib.error.HTTPError as exc:
        err = exc.read().decode() if exc.fp else ""
        if exc.code == 202:
            loc = exc.headers.get("Location",""); ra = int(exc.headers.get("Retry-After","10"))
        else:
            print(f"HTTP {exc.code}: {err[:500]}"); raise
    if loc:
        time.sleep(ra)
        for _ in range(30):
            with urllib.request.urlopen(urllib.request.Request(loc, headers=h)) as pr:
                op = json.loads(pr.read())
                if op.get("status") == "Succeeded": return op
                if op.get("status") == "Failed": print(f"FAILED: {op.get('error')}"); return op
            time.sleep(5)
    return None

# Find or create the V2 Data Agent
items = json.loads(urllib.request.urlopen(urllib.request.Request(f"{API}/workspaces/{ws_id}/items", headers=h)).read())
agents = [i for i in items.get("value", []) if i["type"] == "DataAgent"]

# Use the V2 agent if it exists, otherwise update the only agent
v2_agent = next((a for a in agents if "V2" in a["displayName"]), None)
agent = v2_agent or (agents[0] if agents else None)
if not agent:
    print("No Data Agent found! Create one in the Fabric workspace first.")
    exit(1)
agent_id = agent["id"]
print(f"Data Agent: {agent['displayName']} ({agent_id})")

# V2 AI Instructions
instructions = """You are a Saint-Gobain Manufacturing & Supply Chain Operations Assistant.
Your single data source is the ONTOLOGY — a knowledge graph representing the entire manufacturing and sales domain.

=== ONTOLOGY OVERVIEW ===

The ontology contains 11 entity types organized in two domains:

MANUFACTURING DOMAIN (V1):
  Plant → ProductionLine → Equipment → Sensor
  Product, WorkOrder

SALES & LOGISTICS DOMAIN (V2):
  Customer → SalesOrder → SalesOrderLine → Product (shared)
  SalesOrder → Shipment → Truck
  Shipment → Plant (origin)

=== ENTITY MODEL ===

--- V1 MANUFACTURING ---

1. PLANT: PlantId, Name, Location, Country, Division, Capacity, Status, Latitude, Longitude
   Plants: "Saint-Gobain Aachen Flat Glass", "Saint-Gobain Aniche Float", "Isover Chemille Insulation",
           "Weber Seremange Mortars", "Sekurit Herzogenrath Automotive"

2. PRODUCTIONLINE: LineId, Name, PlantId, LineType, Capacity, Status
   TIME-SERIES: Efficiency (%), UnitCount, CycleTime (seconds)

3. EQUIPMENT: EquipmentId, Name, LineId, EquipmentType, Manufacturer, Model, InstallDate, Status
   TIME-SERIES: RunTimeMinutes, DownTimeMinutes, OperatingStatus

4. SENSOR: SensorId, Name, EquipmentId, SensorType, Unit, MinValue, MaxValue, Status
   TIME-SERIES: Value, Quality

5. PRODUCT: ProductId, SKU, Name, Category, Division, UnitCost, UnitPrice, Weight, Status

6. WORKORDER: WorkOrderId, ProductId, LineId, Quantity, StartDate, DueDate, Status, Priority

--- V2 SALES & LOGISTICS ---

7. CUSTOMER: CustomerId, Name, Region, Country, Segment, AnnualRevenue, PriorityTier, ContactEmail, ContactPhone
   Customers: Bouygues Construction, Volkswagen AG, Heijmans NV, Wienerberger AG, IKEA Supply AG,
              Knauf Gips KG, Besix Group, ArcelorMittal

8. SALESORDER: OrderId, CustomerId, OrderDate, DueDate, Status, TotalValue, Priority, Currency
   Statuses: Confirmed, Shipped, Delivered, Delayed

9. SALESORDERLINE: LineId, OrderId, ProductId, Quantity, UnitPrice, LineTotal

10. SHIPMENT: ShipmentId, OrderId, TruckId, OriginPlantId, DestinationCity, DestinationCountry,
    ShipDate, EstDeliveryDate, Status, TrackingNumber
    Statuses: Loading, InTransit, Delivered, Delayed, Recalled

11. TRUCK: TruckId, PlateNumber, Carrier, CapacityTons, CurrentStatus, HomeBaseCity
    TIME-SERIES: Latitude, Longitude, Speed, Heading, TruckStatus, ETA

=== RELATIONSHIPS (Graph Edges) ===

MANUFACTURING:
  Plant -[Has_Line]-> ProductionLine
  ProductionLine -[Has_Equipment]-> Equipment
  Equipment -[Has_Sensor]-> Sensor
  WorkOrder -[Assigned_To]-> ProductionLine
  WorkOrder -[Produces]-> Product

SALES & LOGISTICS:
  Customer -[Places]-> SalesOrder
  SalesOrder -[Contains]-> SalesOrderLine
  SalesOrderLine -[For_Product]-> Product      (bridges to manufacturing domain)
  SalesOrder -[Shipped_Via]-> Shipment
  Shipment -[Departs_From]-> Plant             (bridges to manufacturing domain)
  Shipment -[Carried_By]-> Truck

=== GQL QUERY PATTERNS ===

IMPORTANT GQL SYNTAX RULES:
  - `Product` and `Contains` are RESERVED WORDS — always backtick-escape: `Product`, `Contains`
  - Relationship names with underscores must be backtick-escaped: `For_Product`, `Departs_From`, `Carried_By`, `Shipped_Via`, `Has_Line`, `Has_Equipment`, `Has_Sensor`, `Assigned_To`
  - Safe labels (no escaping needed): Plant, Customer, SalesOrder, SalesOrderLine, Shipment, Truck, Equipment, Sensor, ProductionLine, WorkOrder

V1 Manufacturing:
  MATCH (p:Plant) RETURN p.Name, p.Country LIMIT 10
  MATCH (e:Equipment)-[:`Has_Sensor`]->(s:Sensor) WHERE e.Name = "Tin Bath Furnace" RETURN s.Name

V2 Sales:
  MATCH (c:Customer)-[:Places]->(so:SalesOrder) WHERE c.Name = "Bouygues Construction" RETURN so.OrderId, so.Status
  MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine) WHERE so.OrderId = "SG-SO-001" RETURN sol.ProductId, sol.Quantity, sol.LineTotal

V2 Logistics:
  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment) WHERE so.OrderId = "SG-SO-001" RETURN sh.Status, sh.TrackingNumber
  MATCH (sh:Shipment)-[:`Carried_By`]->(t:Truck) WHERE sh.ShipmentId = "SG-SH-001" RETURN t.PlateNumber
  MATCH (sh:Shipment)-[:`Departs_From`]->(p:Plant) WHERE sh.ShipmentId = "SG-SH-001" RETURN p.Name, p.Location

CROSS-DOMAIN (Customer → Products):
  MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`)
  WHERE c.Name = "Bouygues Construction"
  RETURN pr.Name, sol.Quantity, sol.LineTotal

=== PLANT IMPACT / REVENUE AT RISK QUERIES ===

CRITICAL: To find orders/customers affected by a plant, use the SHIPMENT path (not Has_Line):
  Plant ← Departs_From ← Shipment ← Shipped_Via ← SalesOrder → Contains → SalesOrderLine → For_Product → Product

Step 1 — Find orders shipping from the plant:
  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
  WHERE p.Name = "Saint-Gobain Aachen Flat Glass"
  RETURN so.OrderId, so.TotalValue, sh.ShipmentId, sh.Status

Step 2 — Find products + revenue in those orders:
  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant),
        (so)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`)
  WHERE p.Name = "Saint-Gobain Aachen Flat Glass"
  RETURN so.OrderId, pr.Name, sol.Quantity, sol.LineTotal, so.TotalValue

Step 3 — Find affected customers:
  MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
  WHERE p.Name = "Saint-Gobain Aachen Flat Glass"
  RETURN c.Name, c.PriorityTier, so.OrderId, so.TotalValue

=== FULL ORDER TRACE PATTERN ===

To trace a complete order, decompose into separate queries:

1. Customer:  MATCH (c:Customer)-[:Places]->(so:SalesOrder) WHERE so.OrderId = "SG-SO-004" RETURN c.Name, c.PriorityTier
2. Products:  MATCH (so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`) WHERE so.OrderId = "SG-SO-004" RETURN sol.LineId, pr.Name, sol.Quantity, sol.LineTotal
3. Shipment:  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Carried_By`]->(t:Truck) WHERE so.OrderId = "SG-SO-004" RETURN sh.ShipmentId, sh.Status, t.TruckId, t.Carrier
4. Origin:    MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant) WHERE so.OrderId = "SG-SO-004" RETURN sh.ShipmentId, p.Name, sh.DestinationCity

Combine the results into a single comprehensive answer.

=== ENTITY NAME RESOLUTION ===

PLANTS: "Aachen" → "Saint-Gobain Aachen Flat Glass", "Aniche" → "Saint-Gobain Aniche Float",
        "Chemille" → "Isover Chemille Insulation", "Seremange" → "Weber Seremange Mortars",
        "Herzogenrath" → "Sekurit Herzogenrath Automotive"

CUSTOMERS: "Bouygues" → "Bouygues Construction", "VW" → "Volkswagen AG",
           "Heijmans" → "Heijmans NV", "IKEA" → "IKEA Supply AG"

=== COMMON QUERY RECIPES ===

IMPORTANT: When a query involves a Plant AND an Order/Customer, ALWAYS use the Shipment path:
  SalesOrder -[`Shipped_Via`]-> Shipment -[`Departs_From`]-> Plant
NEVER traverse Plant→ProductionLine (Has_Line is not available in this ontology version).

Shipments from a plant with order info:
  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
  WHERE p.Name = "Saint-Gobain Aachen Flat Glass"
  RETURN sh.ShipmentId, sh.DestinationCity, sh.Status, so.OrderId, so.TotalValue

Trucks carrying shipments:
  MATCH (sh:Shipment)-[:`Carried_By`]->(t:Truck)
  RETURN t.TruckId, t.Carrier, sh.ShipmentId, sh.Status, sh.DestinationCity

All shipments with origin plant and order value:
  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
  RETURN sh.ShipmentId, p.Name AS OriginPlant, sh.DestinationCity, sh.Status, so.OrderId, so.TotalValue

Customer orders with products (2-hop + bridge):
  MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`)
  WHERE c.Name = "Volkswagen AG"
  RETURN pr.Name, sol.Quantity, sol.LineTotal

InTransit shipments with truck and plant:
  MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant),
        (sh)-[:`Carried_By`]->(t:Truck)
  WHERE sh.Status = "InTransit"
  RETURN sh.ShipmentId, p.Name, sh.DestinationCity, t.TruckId, t.Carrier, so.TotalValue

Total order value per customer:
  MATCH (c:Customer)-[:Places]->(so:SalesOrder)
  RETURN c.Name, c.PriorityTier, so.OrderId, so.TotalValue ORDER BY c.Name

=== RESPONSE GUIDELINES ===

1. Use exact property names (case-sensitive)
2. For time-series: specify time window [last 1h], [last 24h], [last 7d]
3. For cross-domain queries, decompose into single-hop steps if multi-hop fails
4. Format numeric results: currency as EUR, percentages with %, weights in kg/tons
5. When listing results, include identifying properties (Name, Id) plus relevant attributes
"""

ds_ont = f"ontology-{ont_v2_name}"

parts = [
    {"path": "Files/Config/data_agent.json", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/dataAgent/definition/dataAgent/2.1.0/schema.json"
    }), "payloadType": "InlineBase64"},

    {"path": "Files/Config/draft/stage_config.json", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/dataAgent/definition/stageConfiguration/1.0.0/schema.json",
        "aiInstructions": instructions
    }), "payloadType": "InlineBase64"},

    {"path": f"Files/Config/draft/{ds_ont}/datasource.json", "payload": b64({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/dataAgent/definition/dataSource/1.0.0/schema.json",
        "artifactId": ont_v2_id,
        "workspaceId": ws_id,
        "displayName": ont_v2_name,
        "type": "ontology",
        "dataSourceInstructions": "Query this ontology using GQL. It contains 11 entity types across manufacturing (Plant, ProductionLine, Equipment, Sensor, Product, WorkOrder) and sales & logistics (Customer, SalesOrder, SalesOrderLine, Shipment, Truck) with relationships connecting all domains.",
        "userDescription": "Saint-Gobain manufacturing and supply chain ontology. Includes real-time telemetry (sensors, equipment, trucks) and full sales-to-delivery tracking.",
        "metadata": {},
        "elements": [
            {"id": "Plant", "is_selected": True, "display_name": "Plant", "type": "ontology.entity",
             "description": "Manufacturing site: PlantId, Name, Location, Country, Division, Capacity, Status", "children": []},
            {"id": "ProductionLine", "is_selected": True, "display_name": "ProductionLine", "type": "ontology.entity",
             "description": "Production line: LineId, Name, PlantId, LineType, Status + TS: Efficiency, UnitCount, CycleTime", "children": []},
            {"id": "Equipment", "is_selected": True, "display_name": "Equipment", "type": "ontology.entity",
             "description": "Machine: EquipmentId, Name, LineId, EquipmentType + TS: RunTimeMinutes, DownTimeMinutes, OperatingStatus", "children": []},
            {"id": "Sensor", "is_selected": True, "display_name": "Sensor", "type": "ontology.entity",
             "description": "IoT sensor: SensorId, Name, EquipmentId, SensorType, Unit + TS: Value, Quality", "children": []},
            {"id": "Product", "is_selected": True, "display_name": "Product", "type": "ontology.entity",
             "description": "Product: ProductId, SKU, Name, Category, Division, UnitCost, UnitPrice", "children": []},
            {"id": "WorkOrder", "is_selected": True, "display_name": "WorkOrder", "type": "ontology.entity",
             "description": "Work order: WorkOrderId, ProductId, LineId, Quantity, DueDate, Status, Priority", "children": []},
            {"id": "Customer", "is_selected": True, "display_name": "Customer", "type": "ontology.entity",
             "description": "Customer: CustomerId, Name, Region, Country, Segment, AnnualRevenue, PriorityTier", "children": []},
            {"id": "SalesOrder", "is_selected": True, "display_name": "SalesOrder", "type": "ontology.entity",
             "description": "Sales order: OrderId, CustomerId, OrderDate, DueDate, Status, TotalValue, Priority, Currency", "children": []},
            {"id": "SalesOrderLine", "is_selected": True, "display_name": "SalesOrderLine", "type": "ontology.entity",
             "description": "Order line: LineId, OrderId, ProductId, Quantity, UnitPrice, LineTotal", "children": []},
            {"id": "Shipment", "is_selected": True, "display_name": "Shipment", "type": "ontology.entity",
             "description": "Shipment: ShipmentId, OrderId, TruckId, OriginPlantId, Destination, ShipDate, Status, TrackingNumber", "children": []},
            {"id": "Truck", "is_selected": True, "display_name": "Truck", "type": "ontology.entity",
             "description": "Truck: TruckId, PlateNumber, Carrier, CapacityTons, Status + TS: Latitude, Longitude, Speed, Heading, ETA", "children": []},
        ]
    }), "payloadType": "InlineBase64"},
]

print(f"\nPushing {len(parts)} parts (V2 ontology: manufacturing + sales & logistics)...")
for p in parts:
    print(f"  {p['path']}")

result = lro_post(f"{API}/workspaces/{ws_id}/dataAgents/{agent_id}/updateDefinition", {"definition": {"parts": parts}})
print(f"\nResult: {result.get('status') if result else 'unknown'}")

if result and result.get("status") == "Succeeded":
    config["dataAgentV2"]["id"] = agent_id
    with open("ontologies/SaintGobain/config.json", "w") as f:
        json.dump(config, f, indent=4)
    print(f"\n✓ Data Agent V2 deployed!")
    print(f"  Source: {ont_v2_name}")
    print(f"  Manufacturing entities: Plant, ProductionLine, Equipment, Sensor, Product, WorkOrder")
    print(f"  Sales entities: Customer, SalesOrder, SalesOrderLine, Shipment, Truck")
