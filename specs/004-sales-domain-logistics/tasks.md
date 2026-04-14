# Tasks: Sales & Logistics Domain Extension

**Input**: Design documents from `/specs/004-sales-domain-logistics/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (all present), quickstart.md

**Tests**: Included — validation scripts explicitly defined in spec (`tests/validate_v2_deployment.py`, `tests/test_sales_domain.py`).

**Organization**: Tasks grouped by implementation phase from plan.md, mapped to user stories from spec.md. US1 (Ontology), US2 (Sample Data), US3 (Truck Simulator), US4 (V2 Ontology Deploy), US5 (Data Agent V2), US6 (Foundry Agent V2), US7 (Dashboard V2), US8 (Semantic Model V2), US9 (Power Automate Flow 2), US10 (Truck Status on Anomaly), US11 (E2E Validation).

**Critical Constraint**: No task modifies any existing V1 artifact. All V2 items are new Fabric items alongside V1.

## Completion Status (as of 2026-04-14)

| Phase | Tasks | Status | Notes |
|-------|-------|--------|-------|
| Phase 1: Setup & Config | T001-T009 | ✅ Complete | All directories created, config.json extended |
| Phase 2: Sample Data | T010-T017 | ✅ Complete | 5 CSVs generated, ingested to Lakehouse, TruckTelemetry KQL table created |
| Phase 3: V2 Ontology | T018-T041 | ✅ Complete | 11 entities, 11 relationships, 15 bindings, 11 contextualizations deployed |
| Phase 4: Agents V2 | T042-T047 | ✅ Complete | Data Agent V2, Foundry Agent V2 with 10 KB articles, V2 system prompt |
| Phase 5: Truck Simulator | T048-T053 | ✅ Complete | GPS simulator with 6 trucks on 5 European routes |
| Phase 6: Semantic Model V2 | T054-T057 | ❌ Not started | Deferred — not needed for E2E demo |
| Phase 7: Dashboard V2 | T058-T060 | ❌ Not started | Fleet map created manually in Fabric portal |
| Phase 8: Power Automate V2 | T061-T062 | ✅ Complete | Flow configured, E2E tested |
| Phase 9: E2E Validation | T063-T066 | ◐ Partial | Test scripts exist, E2E demo validated |
| Phase 10: Truck Anomaly | T067-T070 | ❌ Not started | Deferred |
| Phase 11: Polish | T071-T075 | ◐ Partial | Demo script, diagrams, dry run done |

**Deployed Fabric Items:**
- Ontology V2: `063d3b53-342a-44c2-a8c7-94754656f9df`
- Data Agent V2: `29386517-ed11-4e35-aad5-6f685d824972`
- Foundry Agent V2: `SG-FoundryAgent-V2` (v2)
- Operations Agent V2: `e055f3e4-f510-4e1c-8a94-fb47dbfaf953`

**Not Deployed:**
- Semantic Model V2 (Phase 6)
- Dashboard V2 (Phase 7 — manual fleet map created instead)

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks in this phase)
- **[Story]**: Which user story this task belongs to (US1–US11)
- All file paths relative to repository root

---

## Phase 1: Setup & Config

**Purpose**: Create directory structure and extend config.json with V2 sections. No existing files are modified beyond additive config.

- [x] T001 [P] Create directory `ontologies/SaintGobain/ontology-v2/entity-types/`
- [x] T002 [P] Create directory `ontologies/SaintGobain/ontology-v2/relationships/`
- [x] T003 [P] Create directory `ontologies/SaintGobain/ontology-v2/bindings/`
- [x] T004 [P] Create directory `ontologies/SaintGobain/ontology-v2/contextualizations/`
- [x] T005 [P] Create directory `ontologies/SaintGobain/foundry-agent-v2/knowledge/`
- [x] T006 [P] Create directory `ontologies/SaintGobain/semantic-model-v2/`
- [x] T007 Add V2 config sections to `ontologies/SaintGobain/config.json` — additive only, no V1 section changes: `ontologyV2`, `dataAgentV2`, `foundryAgentV2`, `semanticModelV2`, `dashboardV2`, `truckSimulator` per `specs/004-sales-domain-logistics/contracts/config-v2-sections.md`
- [x] T008 [P] Create `ontologies/SaintGobain/kql/truck-telemetry-schema.json` — TruckTelemetry table definition with columns: Timestamp (datetime), TruckId (string), Latitude (real), Longitude (real), Speed (real), Heading (real), Status (string), ETA (datetime), RouteId (string), ShipmentId (string) per `specs/004-sales-domain-logistics/contracts/truck-telemetry-schema.md`
- [x] T009 [P] Create `ontologies/SaintGobain/simulator/truck_routes.json` — define 5 European routes (ROUTE-001: Aachen→Paris, ROUTE-002: Herzogenrath→Amsterdam, ROUTE-003: Chemillé→Brussels, ROUTE-004: Serémange→Munich, ROUTE-005: Aniche→Lyon) with 8–12 GPS waypoints each per `specs/004-sales-domain-logistics/contracts/truck-telemetry-schema.md`

**Checkpoint**: `config.json` parses cleanly with V2 sections. V1 sections unchanged. All V2 directories exist. KQL schema and route definitions are valid JSON.

---

## Phase 2: Sample Data Generation & Ingestion (US2 — Priority: P1)

**Goal**: Generate realistic sample CSV data and ingest into Lakehouse as 5 new Delta tables + create TruckTelemetry KQL table.

**Independent Test**: Run the ingestion script, confirm all 5 new Delta tables exist with expected row counts, confirm FK integrity (every ProductId matches existing product, every PlantId matches existing plant), confirm TruckTelemetry KQL table exists.

### Data Generation

- [x] T010 [P] [US2] Generate `ontologies/SaintGobain/data/customers.csv` — ~8 rows, European construction/automotive companies with fields: CustomerId (SG-CU-NNN), Name, Region, Country, Segment, AnnualRevenue, PriorityTier (2 Platinum, 3 Gold, 3 Silver), ContactEmail, ContactPhone per `specs/004-sales-domain-logistics/contracts/sample-data-schema.md`
- [x] T011 [P] [US2] Generate `ontologies/SaintGobain/data/trucks.csv` — ~6 rows with fields: TruckId (SG-TRK-NNN), PlateNumber, Carrier (2–3 European logistics providers), CapacityTons (5–25), CurrentStatus, HomeBaseCity per `specs/004-sales-domain-logistics/contracts/sample-data-schema.md`
- [x] T012 [P] [US2] Generate `ontologies/SaintGobain/data/sales_orders.csv` — ~20 rows with fields: OrderId (SG-SO-NNN), CustomerId (FK→customers.csv), OrderDate, DueDate, Status (Confirmed/Shipped/Delivered mix), TotalValue, Priority (Standard/Expedited/Critical), Currency (EUR) per `specs/004-sales-domain-logistics/contracts/sample-data-schema.md`
- [x] T013 [US2] Generate `ontologies/SaintGobain/data/sales_order_lines.csv` — ~40 rows with fields: LineId (SG-SOL-NNN), OrderId (FK→sales_orders.csv), ProductId (FK→existing products.csv — CRITICAL bridge), Quantity (10–500), UnitPrice, LineTotal per `specs/004-sales-domain-logistics/contracts/sample-data-schema.md` — depends on T012 for valid OrderIds and existing products.csv for valid ProductIds
- [x] T014 [US2] Generate `ontologies/SaintGobain/data/shipments.csv` — ~15 rows with fields: ShipmentId (SG-SH-NNN), OrderId (FK→sales_orders.csv), TruckId (FK→trucks.csv), OriginPlantId (FK→existing plants.csv — CRITICAL bridge), DestinationCity, DestinationCountry, ShipDate, EstDeliveryDate, Status (Loading/InTransit/Delivered/Delayed mix), TrackingNumber per `specs/004-sales-domain-logistics/contracts/sample-data-schema.md` — depends on T011, T012 for valid FK references

### Ingestion

- [x] T015 [US2] Write `deploy/ingest_sales_data.py` — load 5 CSVs from `ontologies/SaintGobain/data/`, create Delta tables in Lakehouse via Fabric REST API (DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT), additive only (do not drop/modify existing tables), use `DefaultAzureCredential`, follow `deploy/ingest_sample_telemetry.py` pattern
- [x] T016 [US2] Add TruckTelemetry KQL table creation to ingestion workflow — use KQL Management API to create table from `ontologies/SaintGobain/kql/truck-telemetry-schema.json`, enable streaming ingestion policy, follow existing `Deploy-KqlTables.ps1` pattern
- [x] T017 [US2] Write FK integrity validation in `deploy/ingest_sales_data.py` — after ingestion, verify all 6 referential integrity rules from `specs/004-sales-domain-logistics/contracts/sample-data-schema.md`: CustomerId, OrderId, ProductId (cross-domain), TruckId, OriginPlantId (cross-domain), Shipment.OrderId

**Checkpoint**: 5 new Lakehouse tables with expected row counts (~8, ~6, ~20, ~40, ~15). TruckTelemetry KQL table exists with streaming ingestion enabled. All FK integrity checks pass. Existing tables untouched.

---

## Phase 3: V2 Ontology — Entity Types, Relationships, Bindings, Contextualizations (US1, US4 — Priority: P1)

**Goal**: Create a complete V2 ontology definition (copy all V1 entities + add 5 sales entities, 6 relationships, bindings, contextualizations) and deploy as a new Fabric item.

**Independent Test (US1)**: Deploy V2 ontology, GQL query confirms 11 entity types, 11 relationships; cross-domain traversal SalesOrderLine→Product and Shipment→Plant resolves correctly.

**Independent Test (US4)**: V2 ontology exists as separate Fabric item `SG_ManufacturingOntology_V2`; V1 ontology `SG_ManufacturingOntology` is byte-for-byte unchanged.

### Copy Existing V1 Definitions

- [x] T018 [P] [US1] Copy 6 existing entity type JSONs from `ontologies/SaintGobain/ontology/entity-types/` → `ontologies/SaintGobain/ontology-v2/entity-types/` (Plant, ProductionLine, Equipment, Sensor, Product, WorkOrder)
- [x] T019 [P] [US1] Copy 5 existing relationship JSONs from `ontologies/SaintGobain/ontology/relationships/` → `ontologies/SaintGobain/ontology-v2/relationships/` (Has_Line, Has_Equipment, Has_Sensor, Produces, Assigned_To)
- [x] T020 [P] [US1] Copy 9 existing binding JSONs from `ontologies/SaintGobain/ontology/bindings/` → `ontologies/SaintGobain/ontology-v2/bindings/`
- [x] T021 [P] [US1] Copy 5 existing contextualization JSONs from `ontologies/SaintGobain/ontology/contextualizations/` → `ontologies/SaintGobain/ontology-v2/contextualizations/`

### New Entity Types

- [x] T022 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/entity-types/customer.json` — Customer entity with 9 properties per `specs/004-sales-domain-logistics/contracts/ontology-v2-schema.md`
- [x] T023 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/entity-types/sales-order.json` — SalesOrder entity with 8 properties per `specs/004-sales-domain-logistics/contracts/ontology-v2-schema.md`
- [x] T024 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/entity-types/sales-order-line.json` — SalesOrderLine entity with 6 properties (includes ProductId bridge FK) per `specs/004-sales-domain-logistics/contracts/ontology-v2-schema.md`
- [x] T025 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/entity-types/shipment.json` — Shipment entity with 10 properties (includes OriginPlantId bridge FK) per `specs/004-sales-domain-logistics/contracts/ontology-v2-schema.md`
- [x] T026 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/entity-types/truck.json` — Truck entity with 6 properties per `specs/004-sales-domain-logistics/contracts/ontology-v2-schema.md`

### New Relationships

- [x] T027 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/relationships/places.json` — Customer→SalesOrder (1:N) per `specs/004-sales-domain-logistics/data-model.md`
- [x] T028 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/relationships/contains.json` — SalesOrder→SalesOrderLine (1:N)
- [x] T029 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/relationships/for-product.json` — SalesOrderLine→Product (N:1) — **BRIDGE** to existing manufacturing domain
- [x] T030 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/relationships/shipped-via.json` — SalesOrder→Shipment (1:N)
- [x] T031 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/relationships/departs-from.json` — Shipment→Plant (N:1) — **BRIDGE** to existing manufacturing domain
- [x] T032 [P] [US1] Create `ontologies/SaintGobain/ontology-v2/relationships/carried-by.json` — Shipment→Truck (N:1)

### New Bindings

- [x] T033 [P] [US1] Create NonTimeSeries binding `ontologies/SaintGobain/ontology-v2/bindings/customer-nts.json` — Customer→DIM_CUSTOMER (Lakehouse)
- [x] T034 [P] [US1] Create NonTimeSeries binding `ontologies/SaintGobain/ontology-v2/bindings/sales-order-nts.json` — SalesOrder→FACT_SALES_ORDER
- [x] T035 [P] [US1] Create NonTimeSeries binding `ontologies/SaintGobain/ontology-v2/bindings/sales-order-line-nts.json` — SalesOrderLine→FACT_SALES_ORDER_LINE
- [x] T036 [P] [US1] Create NonTimeSeries binding `ontologies/SaintGobain/ontology-v2/bindings/shipment-nts.json` — Shipment→FACT_SHIPMENT
- [x] T037 [P] [US1] Create NonTimeSeries binding `ontologies/SaintGobain/ontology-v2/bindings/truck-nts.json` — Truck→DIM_TRUCK
- [x] T038 [P] [US1] Create TimeSeries binding `ontologies/SaintGobain/ontology-v2/bindings/truck-ts.json` — Truck→TruckTelemetry (KQL) with Timestamp, TruckId, Latitude, Longitude, Speed, Heading, Status, ETA per `specs/004-sales-domain-logistics/contracts/ontology-v2-schema.md`

### New Contextualizations

- [x] T039 [P] [US1] Create 6 contextualization JSONs in `ontologies/SaintGobain/ontology-v2/contextualizations/` — one per new relationship (places, contains, for-product, shipped-via, departs-from, carried-by) with FK column mappings per `specs/004-sales-domain-logistics/data-model.md`

### Deployment Script

- [x] T040 [US4] Write `deploy/deploy_ontology_v2.py` — read all entity types, relationships, bindings, contextualizations from `ontologies/SaintGobain/ontology-v2/`, deploy as new Fabric ontology item `SG_ManufacturingOntology_V2` via `fabric_helpers.create_or_update_item`, update `config.json` → `ontologyV2.id`, follow `deploy/deploy_ontology_definition.py` pattern, use `DefaultAzureCredential`
- [x] T041 [US4] Add V1 ontology integrity check to `deploy/deploy_ontology_v2.py` — before and after V2 deployment, verify V1 ontology item ID from `config.ontology.id` is unchanged (same entity count, same relationships)

**Checkpoint**: V2 ontology deployed with 11 entity types, 11 relationships, 15+ bindings, 11 contextualizations. GQL cross-domain query SalesOrderLine→Product resolves. V1 ontology byte-for-byte unchanged.

---

## Phase 4: Data Agent V2 + Foundry Agent V2 (US5, US6 — Priority: P1)

**Goal**: Deploy V2 Data Agent pointing to V2 ontology, then V2 Foundry Agent with extended instructions and 2 new KB articles.

**Independent Test (US5)**: Deploy Data Agent V2, issue GQL query traversing Sensor→ProductionLine→Product→SalesOrderLine→SalesOrder→Customer — full path returns data.

**Independent Test (US6)**: Send test anomaly payload to Foundry Agent V2, confirm response contains 4 sections (Manufacturing Impact, Business Impact with € revenue, Customer Impact with names, Logistics Impact with truck IDs).

### Data Agent V2

- [x] T042 [US5] Write `deploy/deploy_data_agent_v2.py` — follow `deploy/deploy_data_agent.py` pattern, configure with `ontologyV2.id` from config, name `SG_ManufacturingAgent_V2`, update `config.json` → `dataAgentV2.id`, use `DefaultAzureCredential`

### Foundry Agent V2 — Knowledge Base

- [x] T043 [P] [US6] Copy 8 existing KB articles from `ontologies/SaintGobain/foundry-agent/knowledge/` → `ontologies/SaintGobain/foundry-agent-v2/knowledge/` (KB-001 through KB-008)
- [x] T044 [P] [US6] Create `ontologies/SaintGobain/foundry-agent-v2/knowledge/KB-009-supply-chain-impact-assessment.md` — revenue at risk calculation, order priority classification, rescheduling decision matrix per `specs/004-sales-domain-logistics/contracts/foundry-agent-v2.md`
- [x] T045 [P] [US6] Create `ontologies/SaintGobain/foundry-agent-v2/knowledge/KB-010-customer-escalation-procedures.md` — tier-based SLAs (Platinum <1h, Gold <4h, Silver <24h), communication template, escalation matrix per `specs/004-sales-domain-logistics/contracts/foundry-agent-v2.md`

### Foundry Agent V2 — Instructions

- [x] T046 [US6] Create `ontologies/SaintGobain/foundry-agent-v2/instructions.md` — copy V1 system prompt, add Business Impact Assessment section (revenue at risk via ProductionLine→Product→SalesOrderLine traversal), Customer Impact Assessment section (customer names + tiers + escalation), Logistics Impact Assessment section (active shipments + truck actions), structured 4-section response format per `specs/004-sales-domain-logistics/contracts/foundry-agent-v2.md`

### Foundry Agent V2 — Deployment

- [x] T047 [US6] Write `deploy/deploy_foundry_agent_v2.py` — create vector store with 10 KB articles, create Prompt Agent `SG-FoundryAgent-V2` with V2 instructions, update `config.json` → `foundryAgentV2.agentId` and `foundryAgentV2.vectorStoreId`, follow `deploy/deploy_foundry_agent.py` pattern, use `DefaultAzureCredential`

**Checkpoint**: Data Agent V2 resolves cross-domain GQL queries. Foundry Agent V2 responds to anomaly with 4-section business impact analysis including € revenue figures. V1 Data Agent and Foundry Agent unchanged.

---

## Phase 5: Truck GPS Simulator (US3 — Priority: P1)

**Goal**: Implement truck telemetry simulator with GPS waypoint interpolation, ingesting to TruckTelemetry KQL table every 30 seconds.

**Independent Test**: Start truck simulator, wait 2 minutes, query TruckTelemetry in KQL — confirm ~24 rows with valid GPS coordinates progressing along route waypoints, ~12 rows/min for ~6 active trucks.

### Implementation

- [x] T048 [US3] Implement `ontologies/SaintGobain/simulator/truck_simulator.py` — main simulator module: load truck routes from `truck_routes.json`, load config from `config.json` (truckSimulator section), for each active truck interpolate GPS position along route using haversine algorithm per `specs/004-sales-domain-logistics/contracts/truck-telemetry-schema.md`, generate TruckId/Latitude/Longitude/Speed(±10%)/Heading/Status/ETA/RouteId/ShipmentId, ingest to TruckTelemetry KQL via streaming ingest using `azure-kusto-ingest` + `DefaultAzureCredential`, configurable interval (default 30s)
- [x] T049 [US3] Implement GPS waypoint interpolation in `ontologies/SaintGobain/simulator/truck_simulator.py` — elapsed_time × avg_speed → km_traveled → find bracketing waypoints → linear interpolation for lat/lon, bearing calculation for heading, speed with ±10% random variance per `specs/004-sales-domain-logistics/contracts/truck-telemetry-schema.md`
- [x] T050 [US3] Implement truck status lifecycle in `ontologies/SaintGobain/simulator/truck_simulator.py` — Loading (at origin for first 10 min) → InTransit (route traversal) → Delivered (at destination); status transitions based on km_traveled vs route distance; Delayed status for random delay events
- [x] T051 [US3] Add structured startup banner and per-tick logging to `ontologies/SaintGobain/simulator/truck_simulator.py` — show route count, active truck count, KQL target, interval; per-tick: timestamp, truck positions, statuses
- [x] T052 [US3] Add pre-flight check to `ontologies/SaintGobain/simulator/truck_simulator.py` — verify TruckTelemetry KQL table exists before starting (fail with clear error if missing), verify config.json has truckSimulator section
- [x] T053 [P] [US3] Create `deploy/Start-TruckSimulator.ps1` — PowerShell wrapper to launch truck simulator with `--config` pointing to `ontologies/SaintGobain/config.json`, run alongside existing sensor telemetry simulator without interference

**Checkpoint**: Truck simulator runs continuously, ~12 telemetry rows/min for 6 trucks, GPS coordinates follow defined routes. Concurrent with sensor simulator. Pre-flight validates KQL table exists.

---

## Phase 6: Semantic Model V2 (US8 — Priority: P2)

**Goal**: Deploy V2 DirectLake semantic model with all existing manufacturing tables plus 5 new sales/logistics tables, cross-domain relationships, and 5 new DAX measures.

**Independent Test**: Deploy V2 semantic model, confirm DAX queries against "Revenue at Risk", "Customers Impacted", "Orders Delayed", "Active Shipments", "Fleet Utilization %" all return non-zero values with sample data loaded.

### Implementation

- [ ] T054 [P] [US8] Create V2 semantic model definition in `ontologies/SaintGobain/semantic-model-v2/` — include all existing manufacturing tables (DIM_PLANT, DIM_LINE, DIM_EQUIPMENT, DIM_SENSOR, DIM_PRODUCT, DIM_WORKORDER, FACT_INCIDENTS) plus 5 new tables (DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT) with DirectLake bindings
- [ ] T055 [US8] Add cross-domain relationships to V2 semantic model definition — FACT_SALES_ORDER_LINE[ProductId] → DIM_PRODUCT[ProductId], FACT_SHIPMENT[OriginPlantId] → DIM_PLANT[PlantId], FACT_SALES_ORDER[CustomerId] → DIM_CUSTOMER[CustomerId], FACT_SHIPMENT[TruckId] → DIM_TRUCK[TruckId], FACT_SALES_ORDER_LINE[OrderId] → FACT_SALES_ORDER[OrderId], FACT_SHIPMENT[OrderId] → FACT_SALES_ORDER[OrderId]
- [ ] T056 [US8] Add 5 DAX measures to V2 semantic model definition per `specs/004-sales-domain-logistics/plan.md`: Revenue at Risk (SUM of LineTotal for affected products), Customers Impacted (DISTINCTCOUNT CustomerId), Orders Delayed (COUNTROWS filtered), Active Shipments (COUNTROWS InTransit+Loading), Fleet Utilization % (DIVIDE InTransit/total trucks)
- [ ] T057 [US8] Write `deploy/deploy_semantic_model_v2.py` — deploy DirectLake model `SG-Manufacturing-V2` via Fabric REST API, update `config.json` → `semanticModelV2.id`, follow `deploy/deploy_semantic_model.py` pattern, use `DefaultAzureCredential`

**Checkpoint**: V2 semantic model deployed with all tables + relationships + measures. DAX measures return non-zero values. V1 semantic model unchanged.

---

## Phase 7: Dashboard V2 with Fleet Map (US7 — Priority: P2)

**Goal**: Deploy V2 RTI Dashboard with 4 existing manufacturing panels copied from V1 plus new Panel 5 (Live Fleet Map).

**Independent Test**: Open Dashboard V2 while truck simulator running — truck dots appear on map at correct geographic positions, colored by status (green=InTransit, blue=Loading, red=Delayed/Recalled), refreshing every 30 seconds.

### Implementation

- [ ] T058 [P] [US7] Create dashboard V2 definition in `ontologies/SaintGobain/dashboard/` — copy 4 existing panel KQL queries (Live Telemetry, Equipment Health Scorecard, Alert Timeline, OEE Benchmarking) from V1 dashboard definition
- [ ] T059 [US7] Add Panel 5 (Live Fleet Map) KQL query to dashboard V2 definition — `TruckTelemetry | where Timestamp > ago(5m) | summarize arg_max(Timestamp, *) by TruckId | project TruckId, Latitude, Longitude, Status, Speed, ETA` with geo-scatter visualization, status-based color mapping (InTransit=Green, Loading=Blue, Delivered=Gray, Delayed=Orange, Recalled=Red)
- [ ] T060 [US7] Write `deploy/deploy_rti_dashboard_v2.py` — deploy KQL Dashboard `SG-Dashboard-RTI-V2` with 5 panels via Fabric REST API, update `config.json` → `dashboardV2.id`, follow `deploy/deploy_rti_dashboard.py` pattern, use `DefaultAzureCredential`

**Checkpoint**: Dashboard V2 renders 5 panels. Fleet map shows truck dots at correct positions. Auto-refresh every 30s. V1 dashboard unchanged.

---

## Phase 8: Power Automate Flow 2 (US9 — Priority: P2, Manual Configuration)

**Goal**: Document Power Automate Flow 2 setup for parallel anomaly routing to V2 Foundry Agent.

**Independent Test**: Trigger test anomaly — both V1 and V2 Foundry Agents receive the alert and respond independently.

- [x] T061 [US9] Document Power Automate Flow 2 configuration in `specs/004-sales-domain-logistics/quickstart.md` — step-by-step portal instructions: create Automated cloud flow, Fabric Activator trigger (same as Flow 1), HTTP action POST to Foundry Agent V2 endpoint `{foundryAgentV2.projectEndpoint}/agents/{foundryAgentV2.agentId}/runs`, parallel execution with V1 Flow 1
- [x] T062 [US9] Add Flow 2 validation steps to `specs/004-sales-domain-logistics/quickstart.md` — verify both flows active, verify both agents respond to same trigger independently, verify Flow 1 has zero modifications

**Checkpoint**: Flow 2 documented. Both V1 and V2 agents process anomalies independently.

---

## Phase 9: E2E Integration & Validation (US11 — Priority: P3)

**Goal**: Write comprehensive validation scripts and master orchestration. End-to-end demo cycle completes within 90 seconds.

**Independent Test**: Run E2E validation — anomaly injection → V2 agent response with revenue figures → success within 90 seconds.

### Validation Scripts

- [x] T063 [P] [US11] Write `tests/validate_v2_deployment.py` — verify all V2 Fabric items exist (ontology, data agent, foundry agent, semantic model, dashboard), verify 5 new Lakehouse tables with expected row counts, verify TruckTelemetry KQL table exists, verify V1 items unchanged (compare against known IDs from config.json V1 sections)
- [x] T064 [P] [US11] Write `tests/test_sales_domain.py` — test FK integrity across all 6 referential integrity rules, test V2 ontology has 11 entity types and 11 relationships via GQL, test bridge relationships (SalesOrderLine→Product, Shipment→Plant) resolve correctly, test cross-domain traversal path Sensor→ProductionLine→Product→SalesOrderLine→SalesOrder→Customer
- [ ] T065 [US11] Add E2E demo validation to `tests/test_sales_domain.py` — inject test anomaly for Aachen plant, wait for V2 Foundry Agent response (≤30s), verify response contains Business Impact section with € revenue figure, verify response contains Customer Impact with at least one named customer, verify response contains Logistics Impact with at least one truck ID; target full cycle <90s

### Master Orchestration

- [ ] T066 [US11] Write `deploy/Deploy-SalesDomain.ps1` — PowerShell master orchestrator that runs all phases in order: (1) add V2 config, (2) ingest sample data + create KQL table, (3) deploy V2 ontology, (4) deploy V2 data agent, (5) deploy V2 foundry agent, (6) deploy V2 semantic model, (7) deploy V2 dashboard, (8) run validation; each phase reports success/failure, stops on error

**Checkpoint**: All V2 components deployed and validated. `Deploy-SalesDomain.ps1` runs end-to-end. V1 completely untouched.

---

## Phase 10: Truck Status on Anomaly (US10 — Priority: P3)

**Goal**: When an anomaly affects a production line, trucks carrying affected products change status to "Delayed" or "Recalled" visible on the fleet map.

**Independent Test**: Trigger temperature anomaly for Aachen plant → truck carrying affected products changes status in TruckTelemetry KQL within 60 seconds → map dot changes from green to red.

- [ ] T067 [US10] Add anomaly polling to `ontologies/SaintGobain/simulator/truck_simulator.py` — periodically query Alerts table in KQL for new unresolved anomalies, identify affected production line from alert
- [ ] T068 [US10] Implement affected-truck resolution in `ontologies/SaintGobain/simulator/truck_simulator.py` — when anomaly detected: identify products from affected production line (via CSV cross-reference), find order lines for those products, find shipments for those orders, find trucks carrying those shipments
- [ ] T069 [US10] Implement status change logic in `ontologies/SaintGobain/simulator/truck_simulator.py` — change truck status to "Recalled" if currently InTransit, "Delayed" if currently Loading; trucks with status "Delivered" are not affected; write new status in subsequent TruckTelemetry rows
- [ ] T070 [US10] Add E2E anomaly→truck status validation to `tests/test_sales_domain.py` — inject anomaly for specific plant, wait ≤60s, verify at least one truck status changed from InTransit/Loading to Recalled/Delayed in TruckTelemetry, verify dashboard map dot color change

**Checkpoint**: Anomaly triggers truck status cascade. Map shows red dots for recalled trucks within 60s. Full E2E demo cycle <90s.

---

## Phase 11: Polish & Demo Hardening

**Purpose**: Final cleanup, documentation, and demo reliability improvements.

- [x] T071 [P] Update `specs/004-sales-domain-logistics/quickstart.md` with final deployment instructions, troubleshooting additions, and verified demo flow
- [ ] T072 [P] Run `specs/004-sales-domain-logistics/quickstart.md` end-to-end validation — follow all steps from clean state, confirm success
- [ ] T073 [P] Add V2 component descriptions to root `README.md` — document new Sales & Logistics domain capabilities without modifying V1 descriptions
- [ ] T074 Verify V1 unchanged — run all existing V1 validation scripts (`tests/validate_deployment.py`, `tests/test_foundry_agent.py`, `tests/test_operations_agent.py`) and confirm identical results pre/post V2 deployment
- [x] T075 Demo dry run — execute full autonomous demo cycle (sensor simulator + truck simulator + anomaly injection + both agent responses + dashboard updates) and confirm reliable operation for ≥1 hour

**Checkpoint**: Demo-ready. All documentation current. V1 fully intact. V2 operational.

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup) ─────────────────┐
                                  ▼
Phase 2 (Sample Data) ───────────┤
                                  ▼
Phase 3 (Ontology V2) ───────────┤
                                  ▼
Phase 4 (Data Agent + Foundry) ──┤
                                  │
Phase 5 (Truck Simulator) ───────┤  ← Can start after Phase 2 (needs KQL table)
                                  │
                    ┌─────────────┼──────────────┐
                    ▼             ▼              ▼
           Phase 6 (Semantic)  Phase 7 (Dashboard)  Phase 8 (Flow 2)
                    │             │              │
                    └─────────────┼──────────────┘
                                  ▼
                    Phase 9 (E2E Validation)
                                  ▼
                    Phase 10 (Truck Anomaly — P3)
                                  ▼
                    Phase 11 (Polish)
```

### User Story Dependencies

| Story | Depends On | Can Parallel With |
|-------|-----------|-------------------|
| US1 (Ontology Extension) | Phase 1 | US2 (data generation only, not ingestion) |
| US2 (Sample Data) | Phase 1 | US1 (entity definitions) |
| US3 (Truck Simulator) | Phase 2 (KQL table) | US1 after KQL table exists |
| US4 (V2 Ontology Deploy) | US1 + US2 (bindings need tables) | — |
| US5 (Data Agent V2) | US4 | — |
| US6 (Foundry Agent V2) | US5 | — |
| US7 (Dashboard V2) | Phase 2 (KQL table) | US8 |
| US8 (Semantic Model V2) | Phase 2 (Lakehouse tables) | US7 |
| US9 (Power Automate Flow 2) | US6 | US7, US8 |
| US10 (Truck Status on Anomaly) | US3 + US6 | — |
| US11 (E2E Validation) | All P1 + P2 stories | — |

### Parallel Opportunities per Phase

- **Phase 1**: T001–T006 all parallel (directory creation); T008–T009 parallel (independent JSON files)
- **Phase 2**: T010–T012 parallel (independent CSVs); T013–T014 sequential (need FKs from prior CSVs)
- **Phase 3**: T018–T021 parallel (V1 copies); T022–T026 parallel (new entities); T027–T032 parallel (new relationships); T033–T038 parallel (new bindings)
- **Phase 4**: T043–T045 parallel (KB articles); T042 independent of T043–T047
- **Phase 5**: T048–T052 sequential (single module build-up); T053 parallel after T048
- **Phase 6**: T054 → T055 → T056 → T057 sequential (model definition build-up)
- **Phase 7**: T058 parallel; T059 after T058; T060 after T059
- **Phase 9**: T063–T064 parallel (independent test files); T066 after all deploy scripts exist

---

## Implementation Strategy

### MVP (P1 — Phases 1–5)
Core cross-domain intelligence: ontology + data + agents + truck simulator. Demo can show agent side-by-side comparison (V1 mfg-only vs V2 mfg+sales) and truck GPS streaming.

### P2 Increment (Phases 6–8)
Visualization layer: semantic model with DAX measures, dashboard with fleet map, Power Automate parallel routing.

### P3 Increment (Phases 9–10)
Dramatic payoff: truck status cascade on anomaly, E2E validation, demo hardening.

### Task Summary

- **Total tasks**: 75
- **Phase 1 (Setup)**: 9 tasks
- **Phase 2 (Sample Data — US2)**: 8 tasks
- **Phase 3 (Ontology — US1, US4)**: 24 tasks
- **Phase 4 (Agents — US5, US6)**: 6 tasks
- **Phase 5 (Truck Simulator — US3)**: 6 tasks
- **Phase 6 (Semantic Model — US8)**: 4 tasks
- **Phase 7 (Dashboard — US7)**: 3 tasks
- **Phase 8 (Flow 2 — US9)**: 2 tasks
- **Phase 9 (E2E — US11)**: 4 tasks
- **Phase 10 (Truck Anomaly — US10)**: 4 tasks
- **Phase 11 (Polish)**: 5 tasks
- **Parallelizable tasks**: 42 (56%)
