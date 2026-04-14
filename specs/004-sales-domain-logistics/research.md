# Research Notes: Sales & Logistics Domain Extension

**Feature**: 004-sales-domain-logistics | **Date**: 2026-04-12

## R-001: V2 Ontology Approach — Copy + Extend

**Decision**: Copy all existing V1 entity definitions into a new `ontology-v2/` directory, add 5 new entity types, deploy as a new Fabric ontology item `SG_ManufacturingOntology_V2`.

**Rationale**: Absolute zero-risk to V1. The V2 ontology is a complete, self-contained superset. Existing `deploy_ontology_definition.py` already handles multi-entity deployment from a directory — V2 script follows the same pattern with a larger directory.

**Alternatives considered**:
- *Modify V1 ontology in-place*: Rejected — violates FR-010 (V1 must remain untouched) and constitution principle II (script re-runnability on V1).
- *Inherit/reference V1 entities*: Rejected — Fabric ontology API doesn't support cross-ontology entity references. Each ontology item is self-contained.

## R-002: Cross-Domain Bridge Relationships

**Decision**: SalesOrderLine.ProductId → existing Product entity type (via `For_Product` relationship). Shipment.OriginPlantId → existing Plant entity type (via `Departs_From` relationship). Both are standard N:1 relationships in the ontology definition.

**Rationale**: These 2 bridge relationships are the core value proposition — they enable GQL traversal from a manufacturing anomaly (sensor → production line → product) into the sales domain (→ sales order line → sales order → customer). No new entity properties are needed on the existing types — the foreign keys exist only in the new entities.

**Alternatives considered**:
- *Add SalesOrderLineIds as a property on Product*: Rejected — would modify the existing Product entity type definition, violating FR-010.
- *Use a separate mapping table*: Rejected — ontology relationships + contextualizations handle this naturally. A mapping table adds unnecessary complexity.

## R-003: Truck GPS Simulation Strategy

**Decision**: Haversine interpolation along predefined waypoints stored in `truck_routes.json`. 5 routes between SG plant cities and major European destinations. ~6 active trucks, telemetry every 30 seconds via KQL streaming ingest.

**Rationale**: Same ingestion pattern proven in feature 003 (sensor telemetry simulator). Waypoint interpolation produces plausible GPS paths without requiring external routing APIs. Sufficient for demo visualization.

**Key implementation details**:
- Each route is an ordered array of `{lat, lon, km_from_start}` waypoints following major highway corridors
- Speed variation: base 80 km/h ± 10% random variance
- Position calculation: `elapsed_time × speed → km_traveled → interpolate between bracketing waypoints`
- Heading: calculated from position delta between current and next waypoint (bearing)
- Status transitions: InTransit → Loading (at waypoint) → InTransit → Delivered (at destination)

**Alternatives considered**:
- *OpenStreetMap routing API*: Rejected — adds external dependency, network latency, and API limits. Not needed for demo.
- *Random GPS coordinates*: Rejected — produces unrealistic scattered points. Demo audience expects coherent paths.

## R-004: RTI Dashboard V2 — Fleet Map Panel

**Decision**: New Fabric KQL Dashboard item `SG-Dashboard-RTI-V2` with all 4 existing panel queries copied + 1 new fleet map panel. Fleet map uses KQL geo-scatter visualization from TruckTelemetry table.

**Rationale**: Creates V2 as a separate Fabric item. The 4 existing panels prove backward compatibility; the fleet map is the visual differentiator.

**Fleet map KQL query**:
```kql
TruckTelemetry
| where Timestamp > ago(5m)
| summarize arg_max(Timestamp, *) by TruckId
| project TruckId, Latitude, Longitude, Status, Speed, ETA
```

**Status color mapping**: InTransit=Green, Loading=Blue, Delivered=Gray, Delayed=Orange, Recalled=Red

**Alternatives considered**:
- *Modify existing dashboard*: Rejected — violates FR-010.
- *Power BI report instead of KQL Dashboard*: Rejected — KQL Dashboard provides native real-time refresh without manual setup. Consistent with feature 003.

## R-005: Foundry Agent V2 — Extended Instructions

**Decision**: New Prompt Agent `SG-FoundryAgent-V2` in Foundry with copied V1 system prompt + 2 new sections (Business Impact Analysis, Logistics Impact Analysis) + 2 new KB articles (KB-009, KB-010). Independent vector store with all 10 KB articles.

**Rationale**: Separate agent enables side-by-side demo comparison. V1 produces manufacturing-only response; V2 produces full cross-domain response. Independent vector store means no risk to V1 agent.

**V2 response structure**:
```
## Manufacturing Impact
[Same as V1 — affected sensors, equipment, production line]

## Business Impact
- Revenue at Risk: €XXX,XXX
- Affected Orders: [list with order IDs, values, due dates]
- At-Risk Products: [list with product names, quantities]

## Customer Impact
- [Customer Name] ([Priority Tier]) — [Order Value] — [DueDate]
- Recommended escalation: [per KB-010 procedures]

## Logistics Impact
- Active Shipments from [Plant]: [count]
- Affected Trucks: [TruckId] — [Route] — [Status] — Recommended action: [Recall/Hold/Continue]
```

## R-006: Power Automate Flow 2

**Decision**: Separate Power Automate flow, manually configured via portal. Triggered by same Fabric Activator event. Routes HTTP action to V2 Foundry Agent endpoint. Runs in parallel with V1 flow.

**Rationale**: Consistent with feature 002 approach (manual portal setup — documented in quickstart, not scripted). Power Automate doesn't have a public REST API for flow creation that we can script reliably.

## R-007: Semantic Model V2

**Decision**: New DirectLake semantic model `SG-Manufacturing-V2` containing all existing tables + 5 new sales/logistics tables + 5 new DAX measures. Deployed as new Fabric item via `deploy_semantic_model_v2.py`.

**Rationale**: Superset approach — V2 model has everything V1 has plus sales domain. Cross-domain relationships (FACT_SALES_ORDER_LINE→DIM_PRODUCT, FACT_SHIPMENT→DIM_PLANT) make the bridge visible in Power BI.

## R-008: Config.json Extension Strategy

**Decision**: Add new top-level keys to config.json (`ontologyV2`, `dataAgentV2`, `foundryAgentV2`, `semanticModelV2`, `dashboardV2`, `truckSimulator`). No modifications to any existing keys.

**Rationale**: Additive-only change preserves V1 script compatibility. Each V2 deploy script reads its own config section. Existing scripts read their existing sections unchanged.

## R-009: Sample Data Design

**Decision**: ~8 customers, ~20 orders, ~40 order lines, ~15 shipments, ~6 trucks. All foreign keys validated against existing product/plant CSVs.

**Key referential integrity constraints**:
- Every `SalesOrderLine.ProductId` must exist in `products.csv` → `ProductId`
- Every `Shipment.OriginPlantId` must exist in `plants.csv` → `PlantId`
- Every `SalesOrder.CustomerId` must exist in `customers.csv` → `CustomerId`
- Every `Shipment.TruckId` must exist in `trucks.csv` → `TruckId`
- Every `SalesOrderLine.OrderId` must exist in `sales_orders.csv` → `OrderId`
- Every `Shipment.OrderId` must exist in `sales_orders.csv` → `OrderId`

**Customer design**: Mix of real-sounding European companies across Construction (4), Automotive (2), Industrial (1), Retail (1) segments. Priority tiers: Platinum (top 2 by revenue), Gold (3), Silver (3).

## R-010: Truck Status Change on Anomaly (P3)

**Decision**: Truck simulator periodically queries Alerts table in KQL. When a new anomaly is detected for a production line, the simulator identifies affected products → order lines → shipments → trucks, and changes their status to "Recalled" (InTransit) or "Delayed" (Loading) in subsequent telemetry writes.

**Rationale**: This creates the dramatic visual payoff — audience sees truck dots change from green to red on the fleet map. The data flow is: anomaly → Alerts table → simulator polling → status change → TruckTelemetry write → dashboard refresh.

**Deferral note**: This is P3 because it requires all P1 infrastructure (truck simulator, sample data, ontology, KQL table) to be fully operational first.
