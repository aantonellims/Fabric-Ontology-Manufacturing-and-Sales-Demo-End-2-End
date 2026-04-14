# Feature Specification: Real-Time Operations Dashboard + Live Telemetry Simulator

**Feature Branch**: `003-rti-dashboard-simulator`  
**Created**: 2026-04-10  
**Status**: Draft  
**Input**: User description: "Real-Time Operations Dashboard + Live Telemetry Simulator — a Fabric KQL Dashboard for live plant operations visibility and a continuous Python telemetry simulator that drives the Operations Agent autonomously."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Deploy RTI Dashboard with Live Telemetry Panel (Priority: P1)

As a plant manager, I want to open a live dashboard and immediately see real-time sensor readings across my plants so that I can monitor operations without querying data manually.

**Why this priority**: The live telemetry panel is the centrepiece visual — it provides immediate, visible proof that sensor data flows end-to-end, making it the highest-impact demo artefact.

**Independent Test**: Run the dashboard deployment script, open the dashboard in a browser, and confirm that time-series charts render sensor data from the last hour. No other panels are required.

**Acceptance Scenarios**:

1. **Given** the KQL database contains SensorTelemetry rows from the past hour, **When** a user runs the deployment script, **Then** a KQL Dashboard item named "SG-RTI-Dashboard" is created in the workspace.
2. **Given** the dashboard is deployed, **When** a user opens it in the Fabric portal, **Then** a time-series chart displays sensor readings with timestamps on the x-axis and values on the y-axis.
3. **Given** the dashboard is open, **When** a user selects a time range (1 h / 6 h / 24 h), **Then** the telemetry chart updates to show data for the selected window.
4. **Given** no telemetry data exists for the selected window, **When** the panel renders, **Then** the chart displays an empty state with a descriptive message (e.g., "No data for the selected period").

---

### User Story 2 — Deploy RTI Dashboard with Equipment Health Scorecard (Priority: P1)

As a plant manager, I want to see the current status of every piece of equipment at a glance — colour-coded by health — so I can spot faults without drilling into individual records.

**Why this priority**: Equipment health visibility is the second-most-requested demo slide; it uses EquipmentStatus data that is already ingested by 001-ontology-e2e.

**Independent Test**: Deploy the dashboard and confirm a grid of 18 equipment tiles appears with colour-coded status indicators (green = Operating, red = Fault, amber = Maintenance).

**Acceptance Scenarios**:

1. **Given** the EquipmentStatus table contains rows for all 18 equipment items, **When** the dashboard renders, **Then** the scorecard shows one tile per equipment item.
2. **Given** an equipment item has status "Fault", **When** the scorecard renders, **Then** that tile is displayed with a red indicator.
3. **Given** an equipment item has status "Maintenance", **When** the scorecard renders, **Then** that tile is displayed with an amber indicator.
4. **Given** an equipment item has status "Operating", **When** the scorecard renders, **Then** that tile is displayed with a green indicator.

---

### User Story 3 — Deploy RTI Dashboard with Alert Timeline and OEE Panels (Priority: P1)

As a plant manager, I want a chronological timeline of detected anomalies and a comparative OEE benchmarking view so I can correlate alerts with production efficiency.

**Why this priority**: Alert timeline and OEE panels complete the "command centre" experience and demonstrate that the Operations Agent's detections are visible in real time.

**Independent Test**: Deploy the dashboard, inject at least one anomaly via the existing `inject_anomalies.py`, and confirm the alert appears in the timeline panel. Verify OEE bars render per-line data with threshold markers.

**Acceptance Scenarios**:

1. **Given** the Alerts table has rows with varying severity, **When** the dashboard renders, **Then** the Alert Timeline panel displays alerts in chronological order with colour bands by severity.
2. **Given** the ProductionMetrics table has OEE values for multiple lines, **When** the dashboard renders, **Then** the OEE Benchmarking panel shows a comparative bar or column chart with lines on the x-axis and OEE percentage on the y-axis.
3. **Given** an OEE threshold is defined, **When** the OEE panel renders, **Then** a horizontal reference line at the threshold value is visible.
4. **Given** no alerts exist, **When** the Alert Timeline panel renders, **Then** an empty state with a descriptive message is shown.

---

### User Story 4 — Run Telemetry Simulator with Realistic Patterns (Priority: P1)

As a demo operator, I want to start a continuous telemetry simulator that produces normal sensor readings with realistic noise so the dashboard always has fresh live data.

**Why this priority**: Without continuous data, the dashboard panels go stale within minutes. The simulator is the engine that keeps the demo alive.

**Independent Test**: Start the simulator, wait 2 minutes, query SensorTelemetry in KQL, and confirm new rows appear at the configured interval with values within each sensor's min/max range.

**Acceptance Scenarios**:

1. **Given** the simulator is started with default configuration, **When** it runs for 60 seconds, **Then** new SensorTelemetry rows are ingested at the configured interval (default: every 30 seconds).
2. **Given** a sensor has MinValue=120 and MaxValue=145 (e.g., SG-SN-015), **When** the simulator generates a normal reading, **Then** the value falls within that range following a Gaussian distribution centred at the midpoint.
3. **Given** sensor definitions exist in `sensors.csv`, **When** the simulator starts, **Then** it reads sensor metadata (id, min, max, unit) from that file.
4. **Given** configuration specifies a subset of sensor IDs, **When** the simulator starts, **Then** only those sensors emit telemetry.

---

### User Story 5 — Simulator Anomaly Injection (Priority: P1)

As a demo operator, I want the simulator to automatically inject one anomaly at a configurable interval, cycling through the four rule types, so the Operations Agent triggers autonomously without manual intervention.

**Why this priority**: Autonomous anomaly injection is the key differentiator from the current manual `inject_anomalies.py` workflow. It is what makes the demo self-running.

**Independent Test**: Start the simulator, wait for the anomaly interval to elapse, query the Alerts table in KQL, and confirm exactly one new anomaly row appears. After four intervals, confirm all four rule types have been cycled through.

**Acceptance Scenarios**:

1. **Given** the anomaly interval is set to 10 minutes, **When** 10 minutes elapse, **Then** exactly one anomaly event is injected.
2. **Given** the simulator has been running, **When** four successive anomaly intervals have passed, **Then** anomalies have been generated for each of the four rule types: temperature, fault, OEE, and maintenance.
3. **Given** a temperature anomaly is scheduled, **When** the anomaly is injected, **Then** it uses sensor SG-SN-015 (Autoclave Temperature) with a value exceeding the configured temperature threshold.
4. **Given** the simulator is running, **When** the user presses Ctrl+C, **Then** the simulator shuts down cleanly with a log message confirming graceful exit.

---

### User Story 6 — End-to-End: Simulator Feeds Dashboard and Triggers Operations Agent (Priority: P1)

As a demo presenter, I want to start the simulator, open the dashboard, and show a live audience that anomalies appear on the dashboard and trigger the Operations Agent pipeline — all without any manual steps.

**Why this priority**: This is the culminating demo scenario that ties 001, 002, and 003 together into a unified live experience.

**Independent Test**: Start the simulator, open the RTI Dashboard, wait for the first anomaly interval, and confirm: (a) new telemetry appears on the Live Telemetry panel, (b) an alert appears on the Alert Timeline, and (c) the Operations Agent logs show it detected the anomaly.

**Acceptance Scenarios**:

1. **Given** the simulator is running and the dashboard is open, **When** normal telemetry is emitted, **Then** the Live Telemetry panel updates with new data points within the dashboard's refresh cycle.
2. **Given** the simulator injects an anomaly, **When** the Operations Agent's monitoring cycle runs, **Then** the agent detects the anomaly and logs an incident.
3. **Given** the FACT_INCIDENTS table exists in the Lakehouse, **When** the Operations Agent creates an incident, **Then** the Incident Tracker panel (if configured) shows the new incident.
4. **Given** the Operations Agent is not deployed (002 not completed), **When** the simulator injects an anomaly, **Then** the dashboard still displays the anomaly in the Alert Timeline — Operations Agent integration is optional.

---

### User Story 7 — Gradual Degradation Patterns and Shift Simulation (Priority: P2)

As a demo operator, I want to optionally enable gradual degradation patterns (e.g., slow temperature creep before a sudden spike) and day/night/weekend shift variations to make the simulation more realistic for extended demonstrations.

**Why this priority**: This is a polish feature that enhances realism but is not required for the core demo flow.

**Independent Test**: Enable degradation mode in configuration, start the simulator, and confirm that sensor values show a visible upward trend over several intervals before an anomaly is triggered. Enable shift mode and confirm that the value range narrows during "night" hours.

**Acceptance Scenarios**:

1. **Given** gradual degradation is enabled for temperature sensors, **When** the simulator runs, **Then** values trend upward by a configurable increment per interval before reaching the anomaly threshold.
2. **Given** shift simulation is enabled, **When** the simulator runs during configured "night" hours, **Then** the generated values use a reduced range or lower mean to simulate reduced operations.
3. **Given** shift simulation is enabled, **When** the simulator runs during configured "weekend" hours, **Then** the generated values use patterns reflecting lower production throughput.
4. **Given** neither degradation nor shift mode is enabled (defaults), **When** the simulator runs, **Then** behaviour is identical to US4/US5 (flat normal distribution + periodic anomalies).

---

### Edge Cases

- What happens when the KQL database is unreachable during dashboard deployment? The deployment script reports a clear error and exits without creating a partial dashboard item.
- What happens when the simulator cannot authenticate (expired credentials)? The simulator logs an authentication error and exits with a non-zero exit code within 30 seconds of starting.
- What happens when `sensors.csv` is empty or missing? The simulator fails fast with a descriptive error indicating the missing file or empty data.
- What happens when an anomaly injection coincides with a period of no normal telemetry (e.g., simulator was paused)? The anomaly is still injected as a standalone event — anomaly injection is independent of normal telemetry.
- What happens when the dashboard is deployed but the Eventhouse has no data at all? All panels render with empty-state messages; no errors or broken visuals.
- What happens when the configured sensor ID for anomaly injection (SG-SN-015) does not exist in `sensors.csv`? The simulator logs a warning and skips anomaly injection for that cycle, continuing with the next scheduled type.
- What happens when the simulator runs for more than 24 hours? The simulator continues operating with no memory leaks or unbounded resource growth. Log output is bounded (e.g., rotating or size-limited).
- What happens when the dashboard is re-deployed (idempotent run)? The existing dashboard item is updated in place; no duplicate items are created.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboard (Part A)**

- **FR-001**: The system MUST deploy a KQL Dashboard item to the configured Fabric workspace via the Fabric REST API (`POST /v1/workspaces/{workspaceId}/items` with `type: KQLDashboard`). The dashboard definition MUST be a Base64-encoded JSON payload conforming to Fabric's dashboard definition schema (tile-based layout where each tile contains a KQL query and visualization configuration). On update (idempotent re-deploy), the script MUST use `POST /v1/workspaces/{workspaceId}/items/{itemId}/updateDefinition`.
- **FR-002**: The dashboard MUST include a Live Telemetry panel showing time-series sensor readings with a configurable time window (1 h, 6 h, 24 h).
- **FR-003**: The dashboard MUST include an Equipment Health Scorecard panel displaying all equipment items with colour-coded status indicators (Operating = green, Fault = red, Maintenance = amber).
- **FR-004**: The dashboard MUST include an Alert Timeline panel displaying anomalies in chronological order with severity colour bands.
- **FR-005**: The dashboard MUST include an OEE Benchmarking panel showing comparative OEE per production line with threshold reference markers.
- **FR-006**: The dashboard deployment script MUST be idempotent — re-running it updates the existing dashboard rather than creating a duplicate.
- **FR-007**: The dashboard MUST read configuration (workspace ID, Eventhouse connection details) from `ontologies/SaintGobain/config.json`.
- **FR-008**: All dashboard panels MUST display a descriptive empty state when the underlying query returns no data.
- **FR-009**: The deployment script MUST authenticate using DefaultAzureCredential, consistent with existing deployment patterns.

**Simulator (Part B)**

- **FR-010**: The simulator MUST continuously generate telemetry data for all 20 sensors (SG-SN-001 through SG-SN-020) at a configurable interval (default: 30 seconds). A configuration option MAY restrict simulation to a subset of sensor IDs.
- **FR-011**: Normal telemetry values MUST follow a Gaussian distribution centred on the midpoint of each sensor's MinValue/MaxValue range.
- **FR-012**: The simulator MUST inject exactly one anomaly per anomaly interval (default: every 10 minutes), cycling through four rule types in order: temperature, fault, OEE, maintenance. Only one anomaly is injected at a time because Power Automate cannot parallelize Foundry Agent calls in the Operations Agent pipeline.
- **FR-013**: Temperature anomalies MUST use sensor SG-SN-015 (Autoclave Temperature, confirmed resolvable via Data Agent) with a value exceeding the configured temperature threshold (`operationsAgent.thresholds.temperature_max`: 1100 °C). Other sensors emit normal readings only.
- **FR-013a**: Fault anomalies MUST set the target equipment's status to `Fault` in the EquipmentStatus table (threshold: `operationsAgent.thresholds.fault_statuses` includes "Fault").
- **FR-013b**: OEE anomalies MUST inject a ProductionMetrics row with OEE below the configured minimum (`operationsAgent.thresholds.oee_min`: 0.75, i.e., < 75%).
- **FR-013c**: Maintenance anomalies MUST set the target equipment's status to `Maintenance` in the EquipmentStatus table (threshold: `operationsAgent.thresholds.fault_statuses` includes "Maintenance").
- **FR-014**: The simulator MUST read sensor definitions from `ontologies/SaintGobain/data/sensors.csv` and equipment definitions from `equipment.csv`.
- **FR-015**: The simulator MUST read its configuration from `ontologies/SaintGobain/config.json` (interval, anomaly interval, sensor list).
- **FR-016**: The simulator MUST shut down gracefully on Ctrl+C (SIGINT), completing any in-progress ingestion before exiting.
- **FR-017**: The simulator MUST log each telemetry batch and anomaly injection to standard output with timestamps.

**Simulator — Optional Enhancements (P2)**

- **FR-018**: The simulator SHOULD support a gradual degradation mode where sensor values trend toward a threshold over multiple intervals before an anomaly fires.
- **FR-019**: The simulator SHOULD support shift pattern simulation (day/night/weekend) that adjusts value distributions based on time of day or day of week.

**Dashboard — Stretch (P2)**

- **FR-020**: The dashboard SHOULD include an Incident Tracker panel that shows Open → Acknowledged → Resolved funnel if the FACT_INCIDENTS table exists in the Lakehouse.

**Cross-Cutting**

- **FR-021**: This feature MUST NOT modify any resources deployed by 001-ontology-e2e or 002-operations-agent.
- **FR-022**: The feature MUST work independently of 002-operations-agent — the dashboard and simulator are useful on their own even if the Operations Agent is not deployed.

### Non-Functional Requirements

- **NFR-001**: The simulator MUST run continuously for at least 24 hours without memory leaks or unbounded resource growth.
- **NFR-002**: The dashboard MUST render all panels within 5 seconds when the underlying data contains up to 100,000 telemetry rows.
- **NFR-003**: The deployment script MUST complete in under 60 seconds for a fresh deployment.
- **NFR-004**: All scripts MUST follow existing project conventions: Python 3.11+, DefaultAzureCredential, PowerShell wrapper scripts, configuration in config.json.

### Key Entities

- **SensorTelemetry**: Time-series readings from plant sensors. Key attributes: SensorId, Timestamp, Value, Unit, Quality. Source of Live Telemetry panel data.
- **EquipmentStatus**: Current and historical status of equipment items. Key attributes: EquipmentId, Timestamp, Status, RunHours, CycleCount. Source of Equipment Health Scorecard.
- **Alerts**: Detected anomalies from KQL monitoring rules. Key attributes: AlertId, EntityId, EntityType, Timestamp, Severity, Message, IsResolved. Source of Alert Timeline panel. (Schema matches actual KQL table: `EntityId` replaces `SensorId/EquipmentId`, `EntityType` distinguishes Sensor vs Equipment, `Message` replaces `Description`, `IsResolved` tracks resolution state.)
- **ProductionMetrics**: Line-level production efficiency data. Key attributes: LineId, Timestamp, OutputUnits, DefectRate, OEE. Source of OEE Benchmarking panel.
- **FACT_INCIDENTS** (optional): Incident records created by the Operations Agent. Key attributes: IncidentId, Status (Open/Acknowledged/Resolved), CreatedAt, ResolvedAt. Source of Incident Tracker panel (stretch).
- **Sensor Definition**: Static metadata for each sensor. Key attributes: SensorId, Name, EquipmentId, SensorType, Unit, MinValue, MaxValue. Used by the simulator to generate realistic values.
- **Equipment Definition**: Static metadata for each equipment item. Key attributes: EquipmentId, Name, LineId, EquipmentType, Status. Used by the simulator for fault-type anomalies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A plant manager can open the RTI Dashboard and see live sensor data updating within the dashboard's refresh cycle without running any manual queries.
- **SC-002**: The dashboard displays the correct health status for all 18 equipment items, matching the latest EquipmentStatus records.
- **SC-003**: The demo operator can start the simulator with a single command and have telemetry flowing to the dashboard within 30 seconds.
- **SC-004**: The simulator autonomously triggers at least one Operations Agent detection within 15 minutes of starting (when 002 is deployed).
- **SC-005**: The full demo (simulator + dashboard + Operations Agent) runs hands-free for at least 1 hour with no manual intervention.
- **SC-006**: Re-running the dashboard deployment script produces no duplicate items — the existing dashboard is updated in place.
- **SC-007**: All four anomaly rule types (temperature, fault, OEE, maintenance) are exercised within the first 40 minutes of simulator operation.
- **SC-008**: The simulator consumes less than 200 MB of memory after 24 hours of continuous operation.

## Assumptions

- Feature 001-ontology-e2e has been fully deployed: the KQL database, all KQL tables (SensorTelemetry, EquipmentStatus, ProductionMetrics, Alerts), and ingestion are functional.
- The Fabric workspace has sufficient capacity for a KQL Dashboard item (RTI Dashboard does not require premium-only features beyond what is already provisioned).
- The Fabric REST API supports `type: KQLDashboard` item creation with a JSON definition payload (based on current Fabric public preview capabilities).
- Feature 002-operations-agent is optional — the dashboard and simulator deliver standalone value without it.
- The KQL Dashboard auto-refresh interval is at least once per minute (Fabric platform default); exact refresh rate is platform-controlled and not customizable via the definition JSON.
- `sensors.csv` and `equipment.csv` in `ontologies/SaintGobain/data/` remain the source-of-truth for sensor and equipment metadata and are not modified by this feature.
- The Alerts KQL table already exists (created by 001) and follows the schema: SensorId/EquipmentId, Timestamp, Severity, RuleType, Description.
- The simulator writes telemetry using the same ingestion mechanism (streaming/queued ingestion to Eventhouse) used by existing scripts.
- DefaultAzureCredential provides sufficient permissions for both dashboard deployment (Fabric REST API Contributor) and telemetry ingestion (KQL ingestion role).
- The Incident Tracker panel (FR-020) is stretch/P2 and will be included only if the FACT_INCIDENTS Lakehouse table is confirmed to exist at deployment time.
- The `config.json` file already contains structured sections for `workspace`, `eventhouse`, `kqlDatabase`, `operationsAgent` (with `thresholds`), and `foundryAgent` — the simulator and dashboard scripts read from these sections directly; no new config sections are needed.

## Clarifications

### Session 2026-04-10

- Q: What is the default interval between normal telemetry readings? → A: 30 seconds (not 10 seconds); anomaly interval remains 10 minutes.
- Q: What is the KQL Dashboard deployment API format? → A: Fabric REST API `POST /v1/workspaces/{id}/items` with `type: KQLDashboard`; definition is Base64-encoded JSON following Fabric's tile-based dashboard definition schema (each tile has a KQL query + visualization config). Updates use `updateDefinition` endpoint.
- Q: How many sensors should the simulator emit telemetry for by default? → A: All 20 sensors (SG-SN-001 through SG-SN-020). A config option may restrict to a subset.
- Q: What specific threshold values must anomalies exceed to trigger the Operations Agent's 4 playbook rules? → A: Temperature > 1100 °C (SG-SN-015), Equipment Status = "Fault", OEE < 75%, Equipment Status = "Maintenance". Values sourced from `operationsAgent.thresholds` in config.json.
- Q: Why is only one anomaly injected at a time? → A: Power Automate cannot parallelize Foundry Agent calls, so the Operations Agent pipeline processes one anomaly at a time. The simulator respects this constraint by injecting exactly one anomaly per cycle.
