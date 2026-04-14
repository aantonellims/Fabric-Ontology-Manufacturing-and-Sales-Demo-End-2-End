# Implementation Plan: Sales & Logistics Domain Extension

**Branch**: `004-sales-domain-logistics` | **Date**: 2026-04-12 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/004-sales-domain-logistics/spec.md`

## Implementation Status (as of 2026-04-14)

| Phase | Status | Key Deliverable |
|-------|--------|----------------|
| Phase 1: Setup & Config | ✅ Done | Config V2 sections, KQL schema, truck routes |
| Phase 2: Sample Data | ✅ Done | 5 CSVs ingested (8 customers, 20 orders, 40 lines, 15 shipments, 6 trucks) |
| Phase 3: V2 Ontology | ✅ Done | 11 entities, 11 relationships, 15 bindings, 11 contextualizations |
| Phase 4: Agents V2 | ✅ Done | Data Agent V2 + Foundry Agent V2 (10 KB articles) + Operations Agent V2 |
| Phase 5: Truck Simulator | ✅ Done | 6 trucks on 5 European routes, 10-15s interval |
| Phase 6: Semantic Model V2 | ❌ Deferred | Not needed for E2E demo |
| Phase 7: Dashboard V2 | ❌ Deferred | Fleet map created manually in Fabric Geo Map |
| Phase 8: Power Automate V2 | ✅ Done | Flow triggers Foundry Agent V2 with business impact prompt |
| Phase 9: E2E Validation | ◐ Partial | 24/24 GQL tests pass, E2E demo script validated |
| Phase 10: Truck Anomaly | ❌ Deferred | Truck status change on anomaly not implemented |
| Phase 11: Polish | ◐ Partial | Demo script (24 questions), diagrams, dry run done |

**E2E Demo Flow**: Sensor anomaly → Operations Agent V2 detects → Teams notification → User validates → Power Automate → Foundry Agent V2 queries Data Agent V2 → Email with €943K revenue at risk, 4 customers, 4 trucks.

**Key learnings documented in session notes:**
- Fabric remaps entity/property IDs during ontology deployment — cross-domain refs must use deployed IDs
- `Product` and `Contains` are GQL reserved words — require backtick escaping
- Graph model takes 10-20 min to load after ontology creation
- OneLake DFS needs `storage.azure.com` token scope (not `api.fabric.microsoft.com`)
- Operations Agent PlantContext parameter can't be auto-populated from KQL — Foundry Agent discovers plant from EquipmentId

## Summary

Extend the Saint-Gobain Manufacturing Ontology demo with a Sales & Logistics domain to demonstrate cross-domain intelligence. Deploy a V2 ontology containing 5 new entity types (Customer, SalesOrder, SalesOrderLine, Shipment, Truck) with 6 relationships — including 2 bridge relationships (SalesOrderLine→Product, Shipment→Plant) — that connect the new sales domain into the existing manufacturing graph. Back with 5 new Lakehouse Delta tables, a TruckTelemetry KQL table with GPS simulator, a V2 Data Agent, V2 Foundry Agent (extended with supply chain KB articles), V2 Semantic Model (DirectLake with cross-domain measures), and V2 RTI Dashboard (fleet map panel). All V2 artifacts are new Fabric items deployed alongside existing V1 — zero modifications to any V1 resource.

## Technical Context

**Language/Version**: Python 3.11+ (primary), PowerShell 7+ (orchestration)  
**Primary Dependencies**: `azure-identity` (DefaultAzureCredential), `azure-ai-projects` (Foundry Agent SDK), `azure-kusto-data` + `azure-kusto-ingest` (truck simulator), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`, KQL Management API), Ontology GQL API  
**Storage**: Fabric Lakehouse (5 new Delta tables, additive), Fabric Eventhouse/KQL (1 new TruckTelemetry table, additive)  
**Testing**: E2E validation scripts, GQL query tests, manual demo validation  
**Target Platform**: Microsoft Fabric (same workspace as existing deployment)  
**Project Type**: Ontology extension + agentic pipeline enhancement + real-time simulation  
**Performance Goals**: Cross-domain GQL query < 5s; Foundry Agent V2 response < 30s; fleet map refresh every 30s; truck simulator sustains 1h+ continuous operation  
**Constraints**: MUST NOT modify any existing V1 artifacts. All new items created alongside existing ones. Power Automate Flow 2 is manual portal configuration (documented, not scripted).  
**Scale/Scope**: +5 entity types, +6 relationships, +5 bindings, +5 contextualizations, ~8 customers, ~20 orders, ~40 order lines, ~15 shipments, ~6 trucks, TruckTelemetry streaming at ~12 rows/min

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Ontology-Driven Architecture | ✅ PASS | 5 new entity types follow 1:1 mapping to real-world objects (Customer, SalesOrder, SalesOrderLine, Shipment, Truck). Relationships capture operational dependencies. All data bindings connect Lakehouse (master) and KQL (telemetry) via ontology. |
| II. Fabric-Native, Script-First Deployment | ✅ PASS | All V2 artifacts deployed via Python scripts using DefaultAzureCredential + Fabric REST API. PowerShell orchestration wrappers. Config externalized to `config.json` V2 sections. Exception: Power Automate Flow 2 is manual (consistent with 002 approach). |
| III. Separation of Master Data and Telemetry | ✅ PASS | Static sales data (customers, orders, shipments) → Lakehouse Delta tables. Real-time truck GPS telemetry → Eventhouse KQL TruckTelemetry table. Ontology binds both via NonTimeSeries + TimeSeries bindings. |
| IV. Validate Before Deploy | ✅ PASS | Pre-validation on all deployments: verify V1 resources untouched before/after, validate referential integrity (ProductId, PlantId foreign keys), confirm KQL table exists before simulator starts. |
| V. Saint-Gobain Manufacturing Domain | ✅ PASS | Extends with realistic sales domain — European construction/automotive customers, truck routes between SG plant cities (Aachen, Herzogenrath, Chemillé, Serémange, Aniche), product-to-order cross-referencing. |
| VI. Ontology-Centric Data Agent | ✅ PASS | V2 Data Agent uses V2 ontology as single source. Cross-domain queries traverse manufacturing→sales entirely via GQL. Agent never queries Lakehouse/KQL directly. |
| Config in `config.json` | ✅ PASS | New V2 sections (`ontologyV2`, `dataAgentV2`, `foundryAgentV2`, `semanticModelV2`, `dashboardV2`) added to existing config — no modification of V1 sections. |
| `DefaultAzureCredential` | ✅ PASS | All new deploy scripts and truck simulator use `DefaultAzureCredential`. |
| Idempotent scripts | ✅ PASS | All V2 deploy scripts use create-or-update semantics via `fabric_helpers`. |
| Does NOT modify V1 resources | ✅ PASS | V2 ontology, data agent, foundry agent, semantic model, dashboard are all new Fabric items. V1 items verified unmodified by validation scripts. |

**Gate result: PASS — no violations.**

## Project Structure

### Documentation (this feature)

```text
specs/004-sales-domain-logistics/
├── plan.md              # This file
├── research.md          # Phase 0 — technology decisions & rationale
├── data-model.md        # Phase 1 — entity definitions, properties, relationships
├── quickstart.md        # Phase 1 — step-by-step deployment & usage guide
├── contracts/           # Phase 1 — interface contracts
│   ├── ontology-v2-schema.md      # V2 ontology entity/relationship JSON schemas
│   ├── sample-data-schema.md      # CSV column definitions & referential integrity rules
│   ├── truck-telemetry-schema.md  # TruckTelemetry KQL table schema + simulator output format
│   ├── foundry-agent-v2.md        # V2 system prompt structure + KB article format
│   └── config-v2-sections.md      # config.json V2 section schemas
└── tasks.md             # Phase 2 output (NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
deploy/
├── deploy_ontology_v2.py          # Deploys V2 ontology (11 entities, 11 rels) — DEPLOYED
├── deploy_data_agent_v2.py        # Data Agent V2 → V2 ontology — DEPLOYED
├── deploy_foundry_agent_v2.py     # Foundry Agent V2 (KB + Data Agent tool) — DEPLOYED
├── deploy_operations_agent_v2.py  # Operations Agent V2 (anomaly → business impact) — DEPLOYED
├── deploy_semantic_model_v2.py    # Semantic model V2 — NOT DEPLOYED (deferred)
├── ingest_sales_data.py           # Ingest 5 CSVs + create TruckTelemetry KQL — DEPLOYED
├── start_truck_simulator.py       # GPS telemetry simulator (6 trucks, 5 routes) — RUNS ON DEMAND

ontologies/SaintGobain/
├── config.json                    # EXTENDED — add V2 sections (no V1 section changes)
├── data/
│   ├── customers.csv              # NEW — ~8 European customers
│   ├── trucks.csv                 # NEW — ~6 trucks with plate/carrier/capacity
│   ├── sales_orders.csv           # NEW — ~20 orders
│   ├── sales_order_lines.csv      # NEW — ~40 order lines (bridged to existing products)
│   └── shipments.csv              # NEW — ~15 shipments (bridged to existing plants)
├── ontology-v2/                   # NEW — V2 definitions (copy V1 + extend)
│   ├── entity-types/              # 11 entity types (6 existing + 5 new)
│   ├── relationships/             # 11 relationships (5 existing + 6 new)
│   ├── bindings/                  # 14+ bindings (9 existing + 5 new NTS + 1 new TS)
│   └── contextualizations/        # 11 contextualizations (5 existing + 6 new)
├── foundry-agent-v2/              # NEW — V2 agent assets
│   ├── knowledge/                 # 10 KB articles (8 existing copied + 2 new)
│   │   ├── KB-001..KB-008         # Copies of existing articles
│   │   ├── KB-009-supply-chain-impact-assessment.md  # NEW
│   │   └── KB-010-customer-escalation-procedures.md  # NEW
│   └── instructions.md            # NEW — V2 system prompt with sales domain analysis
├── kql/
│   └── truck-telemetry-schema.json  # NEW — TruckTelemetry table schema
├── simulator/
│   └── truck_routes.json          # NEW — 5 European route definitions with GPS waypoints
└── semantic-model-v2/             # NEW — V2 semantic model definition

tests/
├── test_v2_comprehensive.py       # 24/24 GQL queries (L1-L5) — ALL PASS
├── test_v2_gql.py                 # V2 ontology GQL validation — PASS
├── test_data_agent_v2.py          # Data Agent V2 NL queries (15 progressive)
├── e2e_v2_demo.py                 # Full E2E: inject anomaly → poll flow — WORKS
├── diagnose_l5.py                 # Diagnostic for cross-domain query paths
├── inject_anomalies.py            # Inject temperature/fault/OEE anomalies

specs/004-sales-domain-logistics/
├── demo-script-data-agent.md      # 24-question demo script (7 acts)
├── e2e-diagram.drawio             # Architecture diagram (draw.io)
├── e2e-diagram.png                # Architecture diagram (PNG)
```

**Structure Decision**: Follows existing project patterns — flat deploy scripts in `deploy/`, artifacts under `ontologies/SaintGobain/`, tests in `tests/`. V2 artifacts are in parallel directories (`ontology-v2/`, `foundry-agent-v2/`, `semantic-model-v2/`) to avoid any risk of V1 modification. Existing V1 directories (`ontology/`, `foundry-agent/`, `semantic-model/`) are not touched.

## Complexity Tracking

No constitution violations — no entries needed.

---

## Phase 0: Research Summary

See [research.md](research.md) for full decision records.

| # | Decision | Chosen | Key Rationale |
|---|----------|--------|---------------|
| 1 | V2 ontology approach | Copy all existing entity definitions + add new ones → deploy as new Fabric ontology item | Zero risk to V1. New item `SG_ManufacturingOntology_V2` with 11 entity types, 11 relationships. Existing `deploy_ontology_definition.py` patterns reused. |
| 2 | Product/Plant bridge strategy | SalesOrderLine.ProductId → existing Product entity. Shipment.OriginPlantId → existing Plant entity. Cross-domain relationships via standard N:1 ontology relationships. | These 2 bridge relationships are the key differentiator — they enable traversal from sales domain into manufacturing graph without modifying existing entities. |
| 3 | Truck GPS simulation | Haversine interpolation along predefined waypoints. 5 routes × ~6 active trucks. Write TruckTelemetry to KQL every 30s via streaming ingest. | Same ingestion pattern as existing sensor telemetry simulator (003). Waypoint interpolation is sufficient for demo — no need for real road routing. |
| 4 | RTI Dashboard V2 | New Fabric KQL Dashboard item (not modifying existing). Includes all 4 original panel queries + new fleet map panel. | New item avoids V1 modification. Fleet map uses KQL `render scatterchart` or geomap visual with LatLong from TruckTelemetry. |
| 5 | Foundry Agent V2 | New Prompt Agent in Foundry. Copy existing system prompt + add sales impact analysis sections. New vector store with 10 KB articles (8 existing + 2 new: KB-009, KB-010). | Separate agent allows side-by-side demo comparison (V1=manufacturing, V2=manufacturing+business). Independent vector store means no risk to V1 agent. |
| 6 | Power Automate Flow 2 | Separate manual flow triggered by same Fabric Activator. Routes to V2 Foundry Agent. Runs in parallel with V1 flow. | Consistent with feature 002 approach (manual portal setup). Both flows fire independently on same trigger. |
| 7 | Semantic Model V2 | New DirectLake model with all existing tables + 5 new sales tables + cross-domain relationships + new DAX measures (Revenue at Risk, Customers Impacted, Orders Delayed, Active Shipments, Fleet Utilization %). | DirectLake pattern reuses existing deploy_semantic_model.py approach. V2 model is a superset. |
| 8 | Config approach | Extend config.json with new sections (`ontologyV2`, `dataAgentV2`, `foundryAgentV2`, `semanticModelV2`, `dashboardV2`). No modification to existing config sections. All V2 resource IDs stored here. | Per constitution: config in config.json, never hardcoded. Additive config change only. |
| 9 | Sample data design | ~8 customers (European construction/automotive), ~20 orders, ~40 lines, ~15 shipments, ~6 trucks. All FKs validated against existing product/plant CSVs. | Sufficient for demo narrative. Every SalesOrderLine.ProductId maps to existing product CSV. Every Shipment.OriginPlantId maps to existing plant CSV. |
| 10 | Truck status on anomaly (P3) | Simulator queries for trucks carrying affected products and updates their status to "Recalled"/"Delayed" in TruckTelemetry. | Dramatic visual payoff but requires full E2E integration. Deferred to Phase 8 after core infrastructure. |

## Phase 1: Design Summary

See [data-model.md](data-model.md) for entity definitions, [contracts/](contracts/) for interface schemas, [quickstart.md](quickstart.md) for deployment steps.

### New Ontology Entities

| Entity | Type | Lakehouse Table | Key Properties |
|--------|------|-----------------|----------------|
| Customer | Master data | DIM_CUSTOMER | CustomerId, Name, Region, Country, Segment, AnnualRevenue, PriorityTier, ContactEmail |
| SalesOrder | Transactional | FACT_SALES_ORDER | OrderId, CustomerId, OrderDate, DueDate, Status, TotalValue, Priority |
| SalesOrderLine | Transactional | FACT_SALES_ORDER_LINE | LineId, OrderId, ProductId (bridge), Quantity, UnitPrice, LineTotal |
| Shipment | Transactional | FACT_SHIPMENT | ShipmentId, OrderId, TruckId, OriginPlantId (bridge), Destination, ShipDate, DeliveryDate, Status, TrackingNumber |
| Truck | Master+Telemetry | DIM_TRUCK + TruckTelemetry (KQL) | TruckId, PlateNumber, Carrier, Capacity, CurrentStatus; TS: Latitude, Longitude, Speed, Heading, Status, ETA |

### New Relationships

| Relationship | From → To | Cardinality | Type |
|-------------|-----------|-------------|------|
| Places | Customer → SalesOrder | 1:N | Sales domain internal |
| Contains | SalesOrder → SalesOrderLine | 1:N | Sales domain internal |
| For_Product | SalesOrderLine → Product | N:1 | **BRIDGE** to manufacturing |
| Shipped_Via | SalesOrder → Shipment | 1:N | Sales domain internal |
| Departs_From | Shipment → Plant | N:1 | **BRIDGE** to manufacturing |
| Carried_By | Shipment → Truck | N:1 | Sales domain internal |

### New Ontology Bindings

| Entity | Binding Type | Source | Table |
|--------|-------------|--------|-------|
| Customer | NonTimeSeries | Lakehouse | DIM_CUSTOMER |
| SalesOrder | NonTimeSeries | Lakehouse | FACT_SALES_ORDER |
| SalesOrderLine | NonTimeSeries | Lakehouse | FACT_SALES_ORDER_LINE |
| Shipment | NonTimeSeries | Lakehouse | FACT_SHIPMENT |
| Truck | NonTimeSeries | Lakehouse | DIM_TRUCK |
| Truck | TimeSeries | Eventhouse/KQL | TruckTelemetry |

### New Config Sections

```json
{
  "ontologyV2": {
    "id": null,
    "name": "SG_ManufacturingOntology_V2"
  },
  "dataAgentV2": {
    "id": null,
    "name": "SG_ManufacturingAgent_V2"
  },
  "foundryAgentV2": {
    "projectEndpoint": "<same as foundryAgent.projectEndpoint>",
    "agentId": null,
    "agentName": "SG-FoundryAgent-V2",
    "model": "gpt-4o",
    "vectorStoreId": null
  },
  "semanticModelV2": {
    "id": null,
    "name": "SG-Manufacturing-V2"
  },
  "dashboardV2": {
    "id": null,
    "displayName": "SG-Dashboard-RTI-V2"
  },
  "truckSimulator": {
    "telemetry_interval_seconds": 30,
    "routes_file": "ontologies/SaintGobain/simulator/truck_routes.json",
    "truck_count": 6
  }
}
```

### Foundry Agent V2 — Extended Instructions

The V2 system prompt extends V1 with these additional sections:

1. **Business Impact Analysis** — When an anomaly is detected, traverse `ProductionLine → Product → SalesOrderLine → SalesOrder → Customer` to quantify:
   - Revenue at risk (sum of LineTotal for affected order lines, in €)
   - Affected customers (names, priority tiers, contact info)
   - Orders at risk (order IDs, due dates, total values)

2. **Logistics Impact Analysis** — Traverse `Shipment → Truck` for affected plant:
   - Active shipments from the plant (status = InTransit or Loading)
   - Trucks carrying affected cargo (truck IDs, routes, current positions)
   - Recommended actions per truck (recall, reroute, hold, continue)

3. **New KB Articles**:
   - **KB-009**: Supply Chain Impact Assessment — methodology for calculating revenue at risk, customer notification priorities, order rescheduling procedures
   - **KB-010**: Customer Escalation Procedures — tiered response by customer priority (Platinum/Gold/Silver), SLA definitions, communication templates

### Dashboard V2 — Panel Layout

| # | Panel | Source | Visual | Notes |
|---|-------|--------|--------|-------|
| 1 | Live Telemetry | KQL: SensorTelemetry | Time-series line chart | Copy from V1 |
| 2 | Equipment Health Scorecard | KQL: EquipmentStatus | Multi-stat grid | Copy from V1 |
| 3 | Alert Timeline | KQL: Alerts | Time-series bar chart | Copy from V1 |
| 4 | OEE Benchmarking | KQL: ProductionMetrics | Bar chart | Copy from V1 |
| 5 | **Live Fleet Map** | KQL: TruckTelemetry | Geo-scatter/map | **NEW** — truck dots colored by status |

### Semantic Model V2 — New DAX Measures

| Measure | DAX Pattern | Table |
|---------|-------------|-------|
| Revenue at Risk | `CALCULATE(SUM(FACT_SALES_ORDER_LINE[LineTotal]), FILTER(...affected products...))` | FACT_SALES_ORDER_LINE |
| Customers Impacted | `DISTINCTCOUNT(FACT_SALES_ORDER[CustomerId])` filtered by affected orders | FACT_SALES_ORDER |
| Orders Delayed | `COUNTROWS(FILTER(FACT_SALES_ORDER, [Status]="Delayed"))` | FACT_SALES_ORDER |
| Active Shipments | `COUNTROWS(FILTER(FACT_SHIPMENT, [Status] IN {"InTransit","Loading"}))` | FACT_SHIPMENT |
| Fleet Utilization % | `DIVIDE(COUNTROWS(FILTER(DIM_TRUCK, [CurrentStatus]="InTransit")), COUNTROWS(DIM_TRUCK))` | DIM_TRUCK |

### Data Flow (End-to-End with V2)

```
                            ┌─────────────────────────────┐
                            │    Anomaly Detection         │
                            │  (Operations Agent - V1)     │
                            └─────────────┬───────────────┘
                                          │
                            ┌─────────────▼───────────────┐
                            │    Fabric Activator          │
                            └─────┬───────────────┬───────┘
                                  │               │
                          ┌───────▼───┐     ┌─────▼──────┐
                          │ Flow 1    │     │ Flow 2     │
                          │ (V1)      │     │ (V2)       │
                          └───────┬───┘     └─────┬──────┘
                                  │               │
                          ┌───────▼───┐     ┌─────▼──────────────────┐
                          │ Foundry   │     │ Foundry Agent V2       │
                          │ Agent V1  │     │  ┌──────────────────┐  │
                          │           │     │  │ Data Agent V2    │  │
                          │(Mfg only) │     │  │ (V2 Ontology)    │  │
                          └───────────┘     │  │ GQL: Mfg+Sales   │  │
                                            │  └──────────────────┘  │
                                            │  Response:             │
                                            │  • Manufacturing Impact│
                                            │  • Business Impact (€) │
                                            │  • Customer Impact     │
                                            │  • Logistics Impact    │
                                            └────────────────────────┘

Truck Simulator ─────► TruckTelemetry (KQL) ─────► Dashboard V2 (Fleet Map)
                                                          │
                                                    Panels 1-4 (V1 copy)
                                                    Panel 5 (Fleet Map)
```

### Deployment Scripts

| Script | Creates | Pattern |
|--------|---------|---------|
| `deploy/deploy_ontology_v2.py` | V2 Ontology (copy V1 entities + add sales) | `fabric_helpers.create_or_update_item` |
| `deploy/deploy_data_agent_v2.py` | V2 Data Agent → V2 Ontology | Same as `deploy_data_agent.py` with V2 config |
| `deploy/deploy_foundry_agent_v2.py` | V2 Foundry Agent + vector store + 10 KB articles | Same as `deploy_foundry_agent.py` with V2 assets |
| `deploy/deploy_semantic_model_v2.py` | V2 Semantic Model (DirectLake, superset) | Same as `deploy_semantic_model.py` with additional tables |
| `deploy/deploy_rti_dashboard_v2.py` | V2 Dashboard (4 existing panels + fleet map) | Same as `deploy_rti_dashboard.py` with 5th panel |
| `deploy/Deploy-SalesDomain.ps1` | Orchestrates full V2 deployment in order | PowerShell wrapper |

---

## Implementation Phases

### Phase 2: Setup & Infrastructure (P1)

**Goal**: Create feature directory structure, extend config.json, create TruckTelemetry KQL table schema.

**Tasks**:
1. Create `ontologies/SaintGobain/ontology-v2/` directory structure (entity-types, relationships, bindings, contextualizations)
2. Create `ontologies/SaintGobain/foundry-agent-v2/knowledge/` directory
3. Create `ontologies/SaintGobain/semantic-model-v2/` directory
4. Create `ontologies/SaintGobain/simulator/truck_routes.json` — 5 European routes (waypoints between SG plants and customer cities)
5. Add V2 config sections to `config.json` (additive only — no V1 changes):
   - `ontologyV2`, `dataAgentV2`, `foundryAgentV2`, `semanticModelV2`, `dashboardV2`, `truckSimulator`
6. Create `ontologies/SaintGobain/kql/truck-telemetry-schema.json` — TruckTelemetry table definition:
   - Columns: Timestamp (datetime), TruckId (string), Latitude (real), Longitude (real), Speed (real), Heading (real), Status (string), ETA (datetime), RouteId (string), ShipmentId (string)
7. Validation: config.json parseable, V1 sections unchanged, KQL schema valid JSON

### Phase 3: Foundational — Sample Data (P1)

**Goal**: Generate realistic sample CSV data and ingest into Lakehouse as new Delta tables.

**Tasks**:
1. Generate `customers.csv` (~8 rows): European construction/automotive companies
   - Fields: CustomerId, Name, Region, Country, Segment, AnnualRevenue, PriorityTier, ContactEmail, ContactPhone
   - Segments: Construction, Automotive, Industrial, Retail
   - Priority: Platinum (2), Gold (3), Silver (3)
2. Generate `trucks.csv` (~6 rows): Delivery vehicles
   - Fields: TruckId, PlateNumber, Carrier, CapacityTons, CurrentStatus, HomeBaseCity
   - Carriers: 2-3 European logistics providers
3. Generate `sales_orders.csv` (~20 rows): Orders from customers
   - Fields: OrderId, CustomerId, OrderDate, DueDate, Status, TotalValue, Priority, Currency
   - Status: Confirmed, Shipped, Delivered (mix)
   - All CustomerId values must reference valid customers.csv
4. Generate `sales_order_lines.csv` (~40 rows): Line items linking to existing products
   - Fields: LineId, OrderId, ProductId, Quantity, UnitPrice, LineTotal
   - **Critical**: Every ProductId must match an existing product from `products.csv`
   - ~2 lines per order on average
5. Generate `shipments.csv` (~15 rows): Physical deliveries
   - Fields: ShipmentId, OrderId, TruckId, OriginPlantId, DestinationCity, DestinationCountry, ShipDate, EstDeliveryDate, Status, TrackingNumber
   - **Critical**: Every OriginPlantId must match an existing plant from `plants.csv`
   - Every TruckId must match a valid truck
   - Status: Loading, InTransit, Delivered, Delayed (mix)
6. Write ingestion script (extend existing `ingest_sample_telemetry.py` pattern or new script):
   - Load 5 CSVs → create Delta tables in Lakehouse via Fabric REST API
   - Additive: do not drop/modify existing tables
7. Create TruckTelemetry KQL table in Eventhouse (using KQL Management API)
8. Validation: all 5 tables exist with expected row counts, FK integrity checks pass

### Phase 4: Ontology V2 (P1)

**Goal**: Deploy V2 ontology with all existing + new entities as a new Fabric item.

**Tasks**:
1. Copy 6 existing entity type definitions from `ontology/entity-types/` → `ontology-v2/entity-types/`
2. Create 5 new entity type JSON definitions in `ontology-v2/entity-types/`:
   - `customer.json`, `sales-order.json`, `sales-order-line.json`, `shipment.json`, `truck.json`
   - Follow exact same JSON schema as existing definitions
3. Copy 5 existing relationships from `ontology/relationships/` → `ontology-v2/relationships/`
4. Create 6 new relationship JSON definitions in `ontology-v2/relationships/`:
   - `places.json` (Customer→SalesOrder), `contains.json` (SalesOrder→SalesOrderLine)
   - `for-product.json` (SalesOrderLine→Product — BRIDGE)
   - `shipped-via.json` (SalesOrder→Shipment)
   - `departs-from.json` (Shipment→Plant — BRIDGE)
   - `carried-by.json` (Shipment→Truck)
5. Copy 9 existing bindings from `ontology/bindings/` → `ontology-v2/bindings/`
6. Create 5 new NonTimeSeries binding definitions + 1 TimeSeries binding (Truck→TruckTelemetry)
7. Copy 5 existing contextualizations → `ontology-v2/contextualizations/`
8. Create 6 new contextualization definitions (one per new relationship)
9. Write `deploy/deploy_ontology_v2.py`:
   - Read all definitions from `ontology-v2/` directory
   - Deploy as new ontology item `SG_ManufacturingOntology_V2`
   - Update `config.json` → `ontologyV2.id`
10. Validation: V2 ontology has 11 entity types, 11 relationships, 14+ bindings; V1 ontology unchanged

### Phase 5: Data Agent V2 (P1)

**Goal**: Deploy V2 Data Agent pointing to V2 ontology.

**Tasks**:
1. Write `deploy/deploy_data_agent_v2.py`:
   - Follow same pattern as `deploy_data_agent.py`
   - Configure with `ontologyV2.id` from config
   - Name: `SG_ManufacturingAgent_V2`
   - Update `config.json` → `dataAgentV2.id`
2. Validation: GQL cross-domain query succeeds (Sensor → ProductionLine → Product → SalesOrderLine → SalesOrder → Customer)

### Phase 6: Foundry Agent V2 (P1)

**Goal**: Deploy V2 Foundry Agent with extended instructions and knowledge base.

**Tasks**:
1. Copy 8 existing KB articles from `foundry-agent/knowledge/` → `foundry-agent-v2/knowledge/`
2. Create KB-009: Supply Chain Impact Assessment
   - Revenue at risk calculation methodology
   - Cross-domain traversal query patterns
   - Order rescheduling procedures
3. Create KB-010: Customer Escalation Procedures
   - Tiered response by priority (Platinum/Gold/Silver)
   - SLA definitions per tier
   - Communication templates
4. Write `foundry-agent-v2/instructions.md`:
   - Copy existing V1 system prompt content
   - Add "Business Impact Analysis" section (revenue at risk, affected customers)
   - Add "Logistics Impact Analysis" section (affected shipments, truck actions)
   - Add structured response format: Manufacturing Impact / Business Impact / Customer Impact / Logistics Impact
5. Write `deploy/deploy_foundry_agent_v2.py`:
   - Create vector store with 10 KB articles
   - Create Prompt Agent with V2 instructions
   - Name: `SG-FoundryAgent-V2`
   - Update `config.json` → `foundryAgentV2.agentId`, `foundryAgentV2.vectorStoreId`
6. Validation: Send test anomaly payload, confirm response has 4 impact sections with € revenue figures

### Phase 7: Visualization V2 (P2)

**Goal**: Deploy V2 Semantic Model and V2 RTI Dashboard.

**Tasks**:
1. Create semantic model V2 definition in `semantic-model-v2/`:
   - All existing manufacturing tables + relationships
   - 5 new tables: DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT
   - Cross-domain relationships (FACT_SALES_ORDER_LINE → DIM_PRODUCT, FACT_SHIPMENT → DIM_PLANT)
   - 5 new DAX measures: Revenue at Risk, Customers Impacted, Orders Delayed, Active Shipments, Fleet Utilization %
2. Write `deploy/deploy_semantic_model_v2.py`:
   - Deploy DirectLake semantic model `SG-Manufacturing-V2`
   - Update `config.json` → `semanticModelV2.id`
3. Create dashboard V2 definition:
   - Copy 4 existing panel KQL queries
   - Add Panel 5: Live Fleet Map — KQL query against TruckTelemetry with geo-scatter visualization
   ```kql
   TruckTelemetry
   | where Timestamp > ago(5m)
   | summarize arg_max(Timestamp, *) by TruckId
   | project TruckId, Latitude, Longitude, Status, Speed, ETA
   ```
4. Write `deploy/deploy_rti_dashboard_v2.py`:
   - Deploy KQL Dashboard `SG-Dashboard-RTI-V2` with 5 panels
   - Update `config.json` → `dashboardV2.id`
5. Validation: All 5 panels render, fleet map shows truck positions, DAX measures return non-zero values

### Phase 8: Truck GPS Simulator (P1)

**Goal**: Implement truck telemetry simulator with GPS waypoint interpolation.

**Tasks**:
1. Define 5 European truck routes in `simulator/truck_routes.json`:
   - Route origins: Aachen, Herzogenrath, Chemillé, Serémange, Aniche (existing SG plants)
   - Route destinations: Major European cities (Paris, Munich, Amsterdam, Brussels, Lyon)
   - Each route: array of waypoints `[{lat, lon, km_from_start}]`
   - Estimated transit times and distances
2. Implement truck simulator module (extend or parallel to existing telemetry simulator):
   - Load truck routes from JSON
   - For each active truck: interpolate GPS position along route based on elapsed time + speed
   - Haversine-based interpolation between waypoints
   - Generate: TruckId, Latitude, Longitude, Speed (±10% variance), Heading (calculated from position delta), Status, ETA, RouteId, ShipmentId
   - Ingest to TruckTelemetry KQL via streaming ingest (same pattern as sensor telemetry)
   - Config-driven: interval from `config.json` → `truckSimulator.telemetry_interval_seconds`
3. Add truck simulator integration to `deploy/Start-TelemetrySimulator.ps1` (or new `Start-TruckSimulator.ps1`)
4. Validation: Simulator runs for 2+ minutes, ~24 rows ingested, GPS coordinates follow route progression

### Phase 9: Power Automate Flow 2 (P2 — Manual Configuration)

**Goal**: Document Power Automate Flow 2 setup for V2 agent routing.

**Tasks**:
1. Document in `quickstart.md`:
   - Step-by-step Power Automate portal configuration
   - Fabric Activator trigger (same as V1 flow)
   - HTTP action → Foundry Agent V2 endpoint
   - Parallel execution with V1 flow
2. Validation: Both flows trigger on same anomaly, V1 and V2 agents respond independently

### Phase 10: Truck Status on Anomaly (P3)

**Goal**: When an anomaly affects a production line, trucks carrying affected products change status.

**Tasks**:
1. Add logic to truck simulator: listen for anomaly events (query Alerts table periodically)
2. When anomaly detected for a production line:
   - Identify products from that line
   - Find order lines for those products
   - Find shipments for those orders
   - Find trucks carrying those shipments
   - Change truck status to "Recalled" or "Delayed" for InTransit/Loading trucks
3. Validation: Trigger anomaly → truck status changes within 60s → map dot changes color

### Phase 11: Integration & Validation (P3)

**Goal**: End-to-end validation of the complete cross-domain pipeline.

**Tasks**:
1. Write `tests/validate_v2_deployment.py`:
   - Verify all V2 Fabric items exist
   - Verify V1 items unchanged (compare against known state)
   - Verify 5 new Lakehouse tables with expected row counts
   - Verify TruckTelemetry KQL table exists
   - Test cross-domain GQL query
2. Write `tests/test_sales_domain.py`:
   - Test FK integrity: all ProductId, PlantId, CustomerId, TruckId references resolve
   - Test V2 ontology: all 11 entity types, 11 relationships queryable
   - Test bridge relationships: SalesOrderLine→Product, Shipment→Plant
3. E2E demo validation script:
   - Inject anomaly → wait for V2 Foundry Agent response → verify revenue figures
   - Check truck status change → verify dashboard update
   - Target: full cycle < 90 seconds
4. Create `deploy/Deploy-SalesDomain.ps1` — master orchestration:
   ```
   Phase 1: Add V2 config sections
   Phase 2: Ingest sample data (5 tables + TruckTelemetry KQL table)
   Phase 3: Deploy V2 Ontology
   Phase 4: Deploy V2 Data Agent
   Phase 5: Deploy V2 Foundry Agent
   Phase 6: Deploy V2 Semantic Model
   Phase 7: Deploy V2 Dashboard
   Phase 8: Start truck simulator
   Phase 9: Run validation
   ```

---

## Risk Register

| Risk | Impact | Mitigation |
|------|--------|------------|
| V1 ontology accidentally modified | HIGH — breaks existing demo | V2 scripts only read V1 definitions from `ontology-v2/` copies. Validation script confirms V1 items byte-identical before/after. |
| Cross-domain bridge relationships don't resolve in GQL | HIGH — core value proposition fails | Test bridge queries (SalesOrderLine→Product, Shipment→Plant) in isolation before full traversal. Verify FK integrity in sample data. |
| TruckTelemetry KQL table conflicts with existing tables | MEDIUM — eventhouse issues | Use `.create table` (not `.create-or-alter`) with existence check first. Table name is unique. |
| Foundry Agent V2 response doesn't include revenue figures | MEDIUM — demo narrative weakened | Test with known anomaly payload that maps to specific products/orders. KB-009 provides explicit methodology. |
| Power Automate dual-flow interference | LOW — flows are independent | Each flow is a separate trigger→action chain. No shared state. |
| Truck simulator GPS coordinates unrealistic | LOW — visual quality issue | Pre-validate waypoints against known highway corridors. Test map rendering locally. |

---

## Dependency Graph

```
Phase 2: Setup & Config
    │
    ▼
Phase 3: Sample Data ──────────────────────┐
    │                                       │
    ▼                                       ▼
Phase 4: Ontology V2 ──► Phase 5: Data Agent V2 ──► Phase 6: Foundry Agent V2
    │                                                        │
    │                                                        ▼
    │                                                 Phase 9: Flow 2 (manual)
    │
    ├──────────────────────────────────────────────► Phase 7: Visualization V2
    │                                                        │
    │                                                        ▼
    └──────────────────────────────────────────────► Phase 8: Truck Simulator
                                                             │
                                                             ▼
                                                    Phase 10: Status on Anomaly (P3)
                                                             │
                                                             ▼
                                                    Phase 11: Integration & Validation
```

**Critical path**: Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6 → Phase 11
