# Implementation Plan: Real-Time Operations Dashboard + Live Telemetry Simulator

**Branch**: `003-rti-dashboard-simulator` | **Date**: 2026-04-10 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/003-rti-dashboard-simulator/spec.md`

## Summary

Deploy a Fabric KQL Dashboard ("SG-RTI-Dashboard") for live plant operations visibility and enhance the existing Python telemetry simulator to support configurable anomaly injection cycling through 4 rule types (temperature, fault, OEE, maintenance). The dashboard provides 4 panels — Live Telemetry, Equipment Health Scorecard, Alert Timeline, and OEE Benchmarking — all driven by existing KQL tables. The simulator runs continuously, producing normal sensor telemetry at a configurable interval (default 30s) and injecting one anomaly per anomaly interval (default 10 min) to autonomously trigger the Operations Agent pipeline (when 002 is deployed). This feature reads only from existing 001/002 resources and creates no modifications to them.

## Technical Context

**Language/Version**: Python 3.11+ (primary), PowerShell 7+ (orchestration)
**Primary Dependencies**: `azure-identity` (DefaultAzureCredential), `azure-kusto-data` + `azure-kusto-ingest` (simulator), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`)
**Storage**: Fabric Eventhouse/KQL (read+write — SensorTelemetry, EquipmentStatus, ProductionMetrics, Alerts tables), Fabric Lakehouse (read-only — FACT_INCIDENTS for optional P2 panel)
**Testing**: Manual validation scripts (Python), end-to-end integration tests
**Target Platform**: Microsoft Fabric (KQL Dashboard, Eventhouse)
**Project Type**: Deployment scripts + configuration artifacts + long-running simulator
**Performance Goals**: Dashboard renders all panels < 5s with up to 100k telemetry rows; deployment < 60s; simulator memory < 200 MB after 24h
**Constraints**: Must not modify any 001-ontology-e2e or 002-operations-agent resources; dashboard auto-refresh is platform-controlled (Fabric default); single anomaly per cycle (Power Automate serialization constraint)
**Scale/Scope**: 1 KQL Dashboard (4-5 panels), 20 sensors, 18 equipment items, 12 production lines, continuous simulator

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Ontology-Driven Architecture | ✅ PASS | Dashboard queries KQL tables defined by ontology bindings. Simulator writes to same KQL tables. No direct Lakehouse writes. |
| II. Fabric-Native, Script-First Deployment | ✅ PASS | Dashboard deployed via Fabric REST API Python script with PowerShell wrapper. No manual portal clicks for dashboard. |
| III. Separation of Master Data and Telemetry | ✅ PASS | Simulator writes high-frequency data to Eventhouse KQL tables only. Master data (sensors.csv, equipment.csv) read-only. |
| IV. Validate Before Deploy | ✅ PASS | Deploy script queries for existing dashboard item before create; create-or-update semantics via `fabric_helpers.create_or_update_item`. |
| V. Saint-Gobain Manufacturing Domain | ✅ PASS | Dashboard panels show SG-specific entities (20 sensors, 18 equipment, 12 lines). Simulator uses SG sensor/equipment metadata. |
| VI. Ontology-Centric Data Agent | ✅ PASS | Feature does not modify or interact with the Data Agent. Dashboard reads KQL directly (appropriate for real-time dashboards). |
| Config in `config.json` | ✅ PASS | Workspace ID, Eventhouse URI, database name, thresholds — all from `config.json`. New `simulator` and `dashboard` sections added. |
| `DefaultAzureCredential` | ✅ PASS | Dashboard deploy script uses `DefaultAzureCredential`. Simulator uses `DefaultAzureCredential` for Kusto client. |
| Idempotent scripts | ✅ PASS | Dashboard uses `create_or_update_item`. Simulator is start/stop — no idempotency needed. |
| Does NOT modify 001/002 resources | ✅ PASS | Creates new Dashboard item only. Writes to existing KQL tables (append-only). No schema changes, no resource updates. |

**Gate result: PASS — no violations.**

## Project Structure

### Documentation (this feature)

```text
specs/003-rti-dashboard-simulator/
├── plan.md              # This file
├── research.md          # Phase 0 — technology decisions & rationale
├── data-model.md        # Phase 1 — entity definitions & data flow
├── quickstart.md        # Phase 1 — step-by-step deployment & usage guide
├── contracts/           # Phase 1 — interface contracts
│   ├── dashboard-definition.md  # KQL Dashboard JSON schema & tile format
│   ├── simulator-config.md      # config.json extensions for simulator + dashboard
│   └── anomaly-cycle.md         # Anomaly injection contract (4 types, timing, KQL payloads)
└── tasks.md             # Phase 2 output (NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
deploy/
├── deploy_rti_dashboard.py      # NEW — creates/updates KQL Dashboard via Fabric REST API
├── Deploy-RTIDashboard.ps1      # NEW — PowerShell wrapper for dashboard deployment

ontologies/SaintGobain/
├── config.json                  # EXTENDED — add simulator + dashboard sections
├── simulator/
│   ├── telemetry_simulator.py   # ENHANCED — add anomaly cycling, config-driven intervals, DefaultAzureCredential
│   └── requirements.txt         # EXISTING — already has azure-kusto-data, azure-kusto-ingest, azure-identity
├── dashboard/
│   └── dashboard-definition.json # NEW — KQL Dashboard tile-based definition

tests/
├── test_dashboard.py            # NEW — verify dashboard deployment & panel queries
├── test_simulator.py            # NEW — verify simulator config parsing, value generation, anomaly cycling
```

**Structure Decision**: Follows existing project patterns — flat deploy scripts in `deploy/`, artifacts under `ontologies/SaintGobain/`, tests in `tests/`. The existing `telemetry_simulator.py` is enhanced in-place (not replaced) to add anomaly cycling and config-driven operation. A new `dashboard/` folder holds the dashboard definition JSON.

## Complexity Tracking

No constitution violations — no entries needed.

---

## Phase 0: Research Summary

See [research.md](research.md) for full decision records.

| # | Decision | Chosen | Key Rationale |
|---|----------|--------|---------------|
| 1 | KQL Dashboard API format | Fabric REST API `type: KQLDashboard` with Base64 tile-based JSON definition | Only supported creation method; `create_or_update_item` helper already handles this pattern |
| 2 | Dashboard definition schema | Tile-based JSON: each tile = `{ query, visualType, title, layout }` | Matches Fabric's internal dashboard definition format; tiles map 1:1 to spec panels |
| 3 | Simulator architecture | Single-process event loop with `time.sleep()` (enhance existing) | Existing `telemetry_simulator.py` uses this pattern; no async/threading complexity needed for 30s intervals |
| 4 | Anomaly injection strategy | Deterministic round-robin cycle through 4 types on separate timer | Predictable demo flow; matches Power Automate serialization constraint (one at a time) |
| 5 | Simulator auth | `DefaultAzureCredential` (replacing existing `AzureCliCredential`) | Consistency with all other deploy scripts per constitution; supports both CLI and managed identity |
| 6 | Simulator config source | `config.json` (add `simulator` section) with CLI override flags | Centralizes config per constitution; CLI flags for quick demo tweaks |
| 7 | Dashboard KQL queries | Direct KQL queries against Eventhouse tables | Dashboard is a visualization layer — querying KQL directly is appropriate (not via ontology/Data Agent) |
| 8 | Ingestion method | Streaming ingestion via `KustoClient.execute_streaming_ingest` (existing pattern) | Already proven in existing simulator; low latency for real-time dashboard |

## Phase 1: Design Summary

See [data-model.md](data-model.md) for entity definitions, [contracts/](contracts/) for interface schemas, [quickstart.md](quickstart.md) for deployment steps.

### Entities

| Entity | Type | Location |
|--------|------|----------|
| SG-RTI-Dashboard | Fabric KQL Dashboard item | Fabric workspace |
| DashboardDefinition | JSON artifact | `ontologies/SaintGobain/dashboard/dashboard-definition.json` |
| SimulatorConfig | Configuration section | `config.json` → `simulator` |
| DashboardConfig | Configuration section | `config.json` → `dashboard` |
| AnomalyCycle | Runtime state | In-memory round-robin counter (temperature → fault → oee → maintenance) |

### Dashboard Panels (4 tiles)

| # | Panel | KQL Table | Visual Type | Key Query Pattern |
|---|-------|-----------|-------------|-------------------|
| 1 | Live Telemetry | SensorTelemetry | Time-series line chart | `SensorTelemetry \| where Timestamp > ago({timeRange}) \| summarize avg(Value) by SensorId, bin(Timestamp, 1m)` |
| 2 | Equipment Health Scorecard | EquipmentStatus | Multi-stat / grid | `EquipmentStatus \| summarize arg_max(Timestamp, *) by EquipmentId \| project EquipmentId, Status` |
| 3 | Alert Timeline | Alerts | Time-series bar chart | `Alerts \| where Timestamp > ago(24h) \| order by Timestamp desc` |
| 4 | OEE Benchmarking | ProductionMetrics | Bar chart | `ProductionMetrics \| summarize avg(OEE) by LineId \| extend Threshold=0.75` |

### Deployment Scripts

| Script | Creates | API |
|--------|---------|-----|
| `deploy/deploy_rti_dashboard.py` | KQL Dashboard item with 4-tile definition | Fabric REST API (`/items`, `updateDefinition`) via `fabric_helpers` |
| `deploy/Deploy-RTIDashboard.ps1` | Orchestrates dashboard deployment | PowerShell wrapper |

### Simulator Enhancements (vs. existing)

| Change | Current (existing) | New (enhanced) |
|--------|--------------------|----------------|
| Auth | `AzureCliCredential` | `DefaultAzureCredential` (constitution compliance) |
| Config source | CLI args only (`--cluster`, `--database`) | `config.json` primary + CLI overrides |
| Normal telemetry interval | 10s hardcoded | Configurable (default 30s per spec) |
| Anomaly injection | Random 5% probability per entity | Deterministic cycle: 1 anomaly per interval (default 10 min), rotating through 4 types |
| Anomaly types | Random severity alerts | Targeted: temperature (SG-SN-015 > 1100°C), fault (equipment → Fault), OEE (< 75%), maintenance (equipment → Maintenance) |
| Sensor subset | All active sensors | All 20 by default, configurable subset via `config.json` |
| Graceful shutdown | `signal.SIGINT` handler (exists) | Same pattern, confirmed working |
| Shift/degradation (P2) | N/A | Optional config flags, not in initial implementation |

### Data Flow (End-to-End)

```
sensors.csv / equipment.csv                    config.json
        │                                          │
        ▼                                          ▼
  ┌─────────────────────────────────────────────────────┐
  │           Telemetry Simulator (Python)               │
  │  ┌──────────────┐    ┌────────────────────────┐     │
  │  │ Normal Loop   │    │ Anomaly Cycle Timer     │     │
  │  │ (every 30s)   │    │ (every 10min)           │     │
  │  │ 20 sensors    │    │ temp→fault→oee→maint    │     │
  │  │ 18 equipment  │    │ 1 anomaly per cycle     │     │
  │  │ 12 lines      │    │                         │     │
  │  └───────┬───────┘    └───────────┬─────────────┘     │
  └──────────┼────────────────────────┼───────────────────┘
             │                        │
             ▼                        ▼
  ┌─────────────────────────────────────────┐
  │  KQL Eventhouse (streaming ingest)       │
  │  SensorTelemetry │ EquipmentStatus      │
  │  ProductionMetrics │ Alerts             │
  └──────────┬──────────────────────────────┘
             │
      ┌──────┴───────┐
      ▼              ▼
  KQL Dashboard   Operations Agent (002)
  (SG-RTI-Dashboard)  (optional — detects anomalies)
  4 panels            │
                      ▼
                 Power Automate → Foundry Agent
```

---

## Implementation Phases

### Phase 2: Simulator Core (Normal Patterns + Configurable)

**Goal**: Enhance the existing `telemetry_simulator.py` to be config-driven and use `DefaultAzureCredential`.

**Tasks**:
1. Add `simulator` section to `config.json` with fields: `telemetry_interval_seconds` (default 30), `anomaly_interval_minutes` (default 10), `sensor_ids` (default null = all), `enabled_anomaly_types` (default all 4)
2. Refactor `telemetry_simulator.py`:
   - Load config from `config.json` (with CLI override for config path)
   - Replace `AzureCliCredential` with `DefaultAzureCredential`
   - Change default interval from 10s to configurable (30s default)
   - Add structured logging with timestamps
3. Verify normal telemetry generation: Gaussian distribution, values within sensor min/max range
4. Test: start simulator, query KQL after 2 min, confirm rows at expected interval

### Phase 3: Simulator Anomaly Injection

**Goal**: Add deterministic anomaly cycling to the simulator.

**Tasks**:
1. Implement anomaly cycle state: round-robin counter through `[temperature, fault, oee, maintenance]`
2. Implement anomaly timer: separate from normal telemetry loop, fires every `anomaly_interval_minutes`
3. Implement 4 anomaly types matching `inject_anomalies.py` patterns:
   - **Temperature**: SG-SN-015 → SensorTelemetry with Value=1250 (exceeds 1100 threshold)
   - **Fault**: Target equipment → EquipmentStatus with Status="Fault"
   - **OEE**: Target line → ProductionMetrics with OEE=0.48 (below 0.75 threshold)
   - **Maintenance**: Target equipment → EquipmentStatus with Status="Maintenance"
4. Add anomaly Alert row to Alerts table for each injection (matching Alerts schema)
5. Log each anomaly injection with type, target entity, and injected value
6. Test: run simulator, wait for 4 anomaly intervals (~40 min), verify all 4 types appear in Alerts table

### Phase 4: Dashboard Definition + Deploy Script

**Goal**: Create the KQL Dashboard definition and deployment script.

**Tasks**:
1. Create `ontologies/SaintGobain/dashboard/dashboard-definition.json`:
   - 4 tiles (Live Telemetry, Equipment Health, Alert Timeline, OEE Benchmarking)
   - Each tile: KQL query, visual type, title, layout coordinates
   - Time parameter for Live Telemetry panel (1h/6h/24h)
   - Threshold reference line for OEE panel at 0.75
   - Empty state handling in queries (coalesce/default messages)
2. Create `deploy/deploy_rti_dashboard.py`:
   - Load config.json, read dashboard-definition.json
   - Build Fabric item definition (Base64-encoded JSON parts)
   - Use `fabric_helpers.create_or_update_item` with `type="KQLDashboard"`
   - Save dashboard item ID back to `config.json` → `dashboard.id`
3. Create `deploy/Deploy-RTIDashboard.ps1`:
   - PowerShell wrapper following `Deploy-OperationsAgent.ps1` pattern
   - Validates prerequisites (config.json, KQL database exists)
   - Calls Python deploy script
   - Optionally runs validation test
4. Add `dashboard` section to `config.json`: `{ "id": null, "displayName": "SG-RTI-Dashboard" }`
5. Test: run deploy script, verify dashboard item exists in workspace

### Phase 5: Integration + E2E Validation

**Goal**: Verify the full pipeline: simulator → KQL → dashboard (+ optional Operations Agent).

**Tasks**:
1. Create `tests/test_dashboard.py`:
   - Verify dashboard item exists in workspace via Fabric REST API
   - Execute each panel's KQL query independently, verify non-error result
   - Verify dashboard definition has expected number of tiles
2. Create `tests/test_simulator.py`:
   - Unit-level: verify `generate_sensor_reading` produces values in range
   - Unit-level: verify anomaly cycle rotates through 4 types
   - Integration: start simulator for 2 min, verify KQL rows appear
3. E2E test scenario:
   - Start simulator
   - Deploy dashboard (if not already deployed)
   - Wait for first anomaly interval
   - Query Alerts table — verify new anomaly row
   - Query SensorTelemetry — verify fresh telemetry rows
   - If 002 deployed: verify Operations Agent logs detection

### Phase 6: Polish (README, Documentation)

**Goal**: Update project-level documentation and finalize quickstart.

**Tasks**:
1. Update `specs/003-rti-dashboard-simulator/quickstart.md` with final deployment steps
2. Update root `README.md` — add 003 feature to project overview
3. Ensure all scripts have docstrings and usage examples
4. Verify `Start-TelemetrySimulator.ps1` works with enhanced simulator (may need config path update)

---

## Key Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| KQL Dashboard API schema undocumented | Dashboard definition may not render correctly | Phase 0 research: export an existing dashboard via `getDefinition` API to reverse-engineer schema; fallback to minimal tile JSON |
| Streaming ingestion rate limits | Simulator writes may be throttled at 30s intervals for 20 sensors | Batch all sensor readings into single streaming ingest call per table (existing pattern) |
| Dashboard auto-refresh not configurable | Live Telemetry panel may lag | Document expected refresh behavior; KQL Dashboard default is ~30s-1min which is acceptable |
| Existing simulator has external dependencies | `azure-kusto-data` and `azure-kusto-ingest` packages required | Already in `requirements.txt`; documented in quickstart |
| Operations Agent not deployed (002 optional) | Anomaly injection visible on dashboard but no agent detection | By design — FR-022 states standalone value; dashboard shows alerts regardless |
