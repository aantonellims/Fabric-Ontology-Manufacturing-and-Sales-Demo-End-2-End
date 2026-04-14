# Research: Real-Time Operations Dashboard + Live Telemetry Simulator

**Feature**: 003-rti-dashboard-simulator | **Date**: 2026-04-10

## Research Task 1: KQL Dashboard Fabric REST API Format

### Context
The spec requires deploying a KQL Dashboard via Fabric REST API (`POST /v1/workspaces/{workspaceId}/items` with `type: KQLDashboard`). The exact JSON definition schema for KQL Dashboard tiles is not publicly documented in detail.

### Findings

**Dashboard Item Creation**:
- Fabric REST API: `POST /v1/workspaces/{workspaceId}/items` with `type: "KQLDashboard"`
- Definition is a Base64-encoded JSON payload in the `definition.parts` array
- Update: `POST /v1/workspaces/{workspaceId}/items/{itemId}/updateDefinition`
- Existing `fabric_helpers.create_or_update_item` handles this exact pattern (confirmed in codebase)

**Dashboard Definition Schema** (tile-based):
- Top-level structure: `{ "version": "1", "pages": [...] }` or `{ "tiles": [...], "dataSources": [...], "parameters": [...] }`
- Each tile has: `id`, `title`, `query` (KQL), `visualType`, `layout` (x, y, width, height)
- Visual types include: `line`, `bar`, `column`, `table`, `stat`, `multistat`, `pie`, `map`
- Data sources reference the Eventhouse connection string and database name
- Parameters support time range pickers (`_startTime`, `_endTime`)

**Reverse Engineering Approach**:
- Use `fabric_helpers.get_item_definition` on any existing KQL Dashboard in the workspace to capture the exact schema
- If no dashboard exists, create a minimal one in the portal, export via API, and use as template
- The `dashboard-definition.json` artifact will store the full definition for idempotent re-deployment

### Decision
Use Fabric REST API with `type: KQLDashboard` and tile-based JSON definition. Build the definition JSON with 4 tiles and a data source referencing the Eventhouse. Store as `dashboard-definition.json` with template variables (`{{workspaceId}}`, `{{databaseId}}`, `{{queryServiceUri}}`) resolved at deploy time.

### Alternatives Considered
- **Power BI Report instead of KQL Dashboard**: Rejected — KQL Dashboard is purpose-built for real-time KQL data and supports auto-refresh natively. Power BI would require DirectQuery or import, adding latency.
- **Manual portal creation + export**: Rejected for initial creation — but useful as a validation/iteration step. The definition JSON should be deployable without manual portal interaction.

---

## Research Task 2: Simulator Architecture

### Context
The existing `telemetry_simulator.py` in `ontologies/SaintGobain/simulator/` already implements a single-process loop with signal handling, CSV metadata loading, streaming ingestion, and value generation. The spec requires enhancing it with anomaly cycling and config-driven operation.

### Findings

**Existing Simulator Capabilities** (confirmed in codebase):
- Single-process `while RUNNING` loop with `time.sleep()`
- Loads sensors, equipment, lines from CSV files
- Generates Gaussian sensor readings centered on midpoint with σ = (max-min)/6
- Generates random equipment status with weighted distribution
- Generates production metrics with random OEE (0.65-0.92)
- Random alerts with 5% probability (not targeted)
- Streaming ingestion via `KustoClient.execute_streaming_ingest`
- Graceful shutdown via `signal.SIGINT` handler
- Dependencies: `azure-kusto-data>=4.0.0`, `azure-kusto-ingest>=4.0.0`, `azure-identity>=1.15.0`

**Gaps vs. Spec Requirements**:
1. Auth: Uses `AzureCliCredential` — needs `DefaultAzureCredential`
2. Config: CLI args only — needs `config.json` primary source
3. Interval: Hardcoded 10s — needs configurable (default 30s)
4. Anomalies: Random 5% probability — needs deterministic cycle through 4 types
5. Anomaly values: Random severity — needs spec-compliant values (1250°C, Fault status, 48% OEE, Maintenance status)

**Threading/Async Not Needed**:
- 30s interval is ample for batch ingestion (20 sensors + 18 equipment + 12 lines ≈ 50 rows per batch)
- Streaming ingest takes ~1-2s per batch
- Anomaly timer can be a simple counter within the main loop (no separate thread)

### Decision
Enhance the existing simulator in-place. Keep single-process architecture. Add anomaly cycle as a counter that triggers when `elapsed_time % anomaly_interval == 0`. Switch to `DefaultAzureCredential`. Add config.json loading with CLI overrides.

### Alternatives Considered
- **New simulator from scratch**: Rejected — existing code covers 80% of requirements. Rewriting wastes effort and risks regressions.
- **Async/threading for anomaly timer**: Rejected — unnecessary complexity. The anomaly check is a simple modulo operation in the main loop.
- **Separate anomaly injector process**: Rejected — adds operational complexity (two processes to manage). Single process is simpler for demo operators.

---

## Research Task 3: Anomaly Injection Timing & Types

### Context
The spec requires cycling through 4 anomaly types (temperature, fault, OEE, maintenance) one at a time. The existing `inject_anomalies.py` already defines the exact KQL payloads for each type.

### Findings

**Anomaly Type Definitions** (from `inject_anomalies.py` and spec):

| Type | Target | Table | Payload | Threshold |
|------|--------|-------|---------|-----------|
| temperature | SG-SN-015 (Autoclave Temperature) | SensorTelemetry | Value=1250 | >1100°C |
| fault | SG-EQ-004 (Magnetron Sputter Coater) | EquipmentStatus | Status="Fault" | fault_statuses includes "Fault" |
| oee | SG-LN-001 (Float Line 1) | ProductionMetrics | OEE=0.48 | <0.75 |
| maintenance | SG-EQ-008 (Autoclave Unit) | EquipmentStatus | Status="Maintenance" | fault_statuses includes "Maintenance" |

**Timing Strategy**:
- Normal telemetry: every 30s (configurable)
- Anomaly injection: every 10 min (configurable)
- Implementation: track `last_anomaly_time` and `anomaly_index` (0-3)
- Each cycle: inject anomaly type at index, increment index mod 4
- First anomaly fires at `anomaly_interval_minutes` after start (not immediately)

**Alert Row for Each Anomaly**:
Each anomaly injection should also write an Alert row so the dashboard's Alert Timeline panel shows it immediately (not waiting for Operations Agent detection):
```
AlertId: ALT-{date}-{counter}
EntityId: {target entity ID}
EntityType: Sensor | Equipment | Line
Timestamp: now
Severity: Critical
Message: "Simulated {type} anomaly: {description}"
IsResolved: false
```

### Decision
Round-robin cycle with 4 fixed anomaly types. Timer based on elapsed seconds since start (modulo check in main loop). Each anomaly writes to the target KQL table AND writes an Alert row. Anomaly target entities are configurable in `config.json` but default to the proven entities from `inject_anomalies.py`.

### Alternatives Considered
- **Random anomaly selection**: Rejected — not predictable for demos. Presenter needs to know which anomaly is next.
- **Multiple anomalies per cycle**: Rejected — Power Automate serialization constraint (FR-012). One at a time.
- **Anomaly-only mode (no normal telemetry)**: Partially adopted — config option for `sensor_ids: []` would disable normal telemetry, but anomalies always fire.

---

## Research Task 4: Dashboard Auto-Refresh

### Context
The spec requires the dashboard to show "live" data. KQL Dashboard has built-in auto-refresh capabilities.

### Findings

- KQL Dashboard supports auto-refresh with configurable intervals (minimum 30 seconds)
- Auto-refresh is set in the dashboard definition JSON under page/dashboard-level settings
- The refresh interval can be set to 30s, 1m, 5m, 10m, 30m, or 1h
- With 30s simulator interval and 30s dashboard refresh, data appears within ~1 minute of generation

### Decision
Set dashboard auto-refresh to 1 minute (60s) in the definition. This provides near-real-time visibility without excessive query load. The exact refresh behavior is also influenced by Fabric platform settings.

### Alternatives Considered
- **30s refresh**: Rejected — may cause excessive KQL query load for 4 panels. 1 minute is adequate for demo.
- **Manual refresh only**: Rejected — defeats the "live" dashboard purpose.

---

## Research Task 5: Ingestion Method (Streaming vs. Queued)

### Context
The existing simulator uses `execute_streaming_ingest`. The existing `ingest_sample_telemetry.py` uses `.ingest inline` commands via management endpoint.

### Findings

- **Streaming ingestion** (`execute_streaming_ingest`): Low latency (~seconds), data immediately queryable. Used by existing simulator. Requires streaming ingestion enabled on the database.
- **Inline ingest** (`.ingest inline into table`): Also immediate. Used by `ingest_sample_telemetry.py` and `inject_anomalies.py`. Simpler (no SDK, just HTTP POST to management endpoint).
- Both methods work. Streaming ingestion via SDK is cleaner for continuous operation.

### Decision
Keep streaming ingestion via `KustoClient` SDK (existing pattern in simulator). For the dashboard deploy script (which doesn't ingest data), no ingestion method is needed.

### Alternatives Considered
- **Switch to inline ingest**: Rejected — streaming ingestion via SDK is already working and more appropriate for continuous simulator. Inline ingest is better for one-shot scripts.
- **Queued ingestion**: Rejected — adds latency (minutes) which defeats real-time purpose.
