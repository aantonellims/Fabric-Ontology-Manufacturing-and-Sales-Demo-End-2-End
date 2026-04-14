# Tasks: Real-Time Operations Dashboard + Live Telemetry Simulator

**Input**: Design documents from `/specs/003-rti-dashboard-simulator/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (all present)

**Tests**: Included — test files explicitly requested (`tests/test_dashboard.py`, `tests/test_simulator.py`).

**Organization**: Tasks grouped by user story. US1–US3 are co-delivered (single KQL Dashboard artifact with 4 tiles). US4–US5 enhance the existing simulator. US6 is E2E validation. US7 is P2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks in this phase)
- **[Story]**: Which user story this task belongs to (US1–US7)
- All file paths are relative to repository root

---

## Phase 1: Setup (Configuration Extensions)

**Purpose**: Extend `config.json` with new sections required by both the simulator and dashboard deploy scripts. No existing sections are modified.

- [ ] T001 Add `simulator` section to `ontologies/SaintGobain/config.json` with fields: `telemetry_interval_seconds` (30), `anomaly_interval_minutes` (10), `sensor_ids` (null), `enabled_anomaly_types` (all 4), and `anomaly_targets` object per `specs/003-rti-dashboard-simulator/contracts/simulator-config.md`
- [ ] T002 Add `dashboard` section to `ontologies/SaintGobain/config.json` with fields: `id` (null), `displayName` ("SG-RTI-Dashboard")

**Checkpoint**: `config.json` has `simulator` and `dashboard` sections. Existing scripts still read their own sections without issue.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: No new foundational infrastructure needed — 001-ontology-e2e provides all KQL tables, Eventhouse, and ingestion infrastructure. The existing `requirements.txt` already includes `azure-identity`, `azure-kusto-data`, and `azure-kusto-ingest`.

**⚠️ SKIP**: Proceed directly to user story phases.

---

## Phase 3: User Story 4 — Telemetry Simulator with Realistic Patterns (Priority: P1) 🎯 MVP

**Goal**: Enhance the existing `telemetry_simulator.py` to be config-driven, use `DefaultAzureCredential`, and support configurable telemetry intervals.

**Independent Test**: Start the simulator, wait 2 minutes, query `SensorTelemetry` in KQL, and confirm new rows appear at the configured interval (30s default) with values within each sensor's min/max range.

### Implementation for User Story 4

- [ ] T003 [US4] Replace `AzureCliCredential` with `DefaultAzureCredential` in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — update import and credential instantiation
- [ ] T004 [US4] Add config.json loading to `ontologies/SaintGobain/simulator/telemetry_simulator.py` — new `load_config()` function that reads `ontologies/SaintGobain/config.json` and extracts `kqlDatabase.queryServiceUri`, `kqlDatabase.name`, and `simulator.*` fields; fall back to defaults if `simulator` section is absent
- [ ] T005 [US4] Replace CLI arg parsing in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — change `--cluster`/`--database` (required) to `--config` (path to config.json, default `ontologies/SaintGobain/config.json`), keep `--interval`, `--data-dir`, add `--anomaly-interval`, `--sensors` (comma-separated IDs), `--no-anomalies`; CLI values override config.json values
- [ ] T006 [US4] Change default telemetry interval from 10s to configurable 30s (from `simulator.telemetry_interval_seconds`) and add `sensor_ids` subset filtering (from `simulator.sensor_ids`) in `ontologies/SaintGobain/simulator/telemetry_simulator.py`
- [ ] T007 [US4] Add structured startup banner and per-tick logging in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — banner shows cluster, database, interval, anomaly interval, sensor/equipment/line counts; per-tick log shows timestamp, tick number, row counts, and anomaly status
- [ ] T008 [US4] Update `deploy/Start-TelemetrySimulator.ps1` to pass `--config` flag pointing to `$OntologyPath/config.json` instead of `--cluster`/`--database` args; remove `$env:KUSTO_CLUSTER` and `$env:KUSTO_DATABASE` lines

**Checkpoint**: Simulator runs with `python ontologies/SaintGobain/simulator/telemetry_simulator.py` (no required args). Reads config from `config.json`. Uses `DefaultAzureCredential`. Telemetry at 30s interval.

---

## Phase 4: User Story 5 — Simulator Anomaly Injection (Priority: P1)

**Goal**: Add deterministic anomaly cycling to the simulator — one anomaly per interval, rotating through temperature → fault → OEE → maintenance.

**Independent Test**: Start the simulator, wait for the anomaly interval (10 min default), query the `Alerts` table in KQL, and confirm exactly one new anomaly row appears. After four intervals (~40 min), confirm all four rule types have cycled.

### Implementation for User Story 5

- [ ] T009 [US5] Implement anomaly cycle state machine in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — add `ANOMALY_TYPES` list, `anomaly_index` counter (mod 4), `next_anomaly_time` tracker; check timer in main loop; read `enabled_anomaly_types` from config to filter cycle; anomaly fires at `anomaly_interval_minutes` after start, not immediately
- [ ] T010 [US5] Implement 4 anomaly type injectors in `ontologies/SaintGobain/simulator/telemetry_simulator.py` per `specs/003-rti-dashboard-simulator/contracts/anomaly-cycle.md`: temperature (SG-SN-015 → SensorTelemetry Value=1250), fault (SG-EQ-004 → EquipmentStatus Status="Fault"), oee (SG-LN-001 → ProductionMetrics OEE=0.48), maintenance (SG-EQ-008 → EquipmentStatus Status="Maintenance"); read target entities and values from `simulator.anomaly_targets` in config
- [ ] T011 [US5] Add Alert row generation for each anomaly in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — write one row to `Alerts` table per injection with format `AlertId=ALT-{YYYYMMDD}-{NNNN}`, `EntityType` = Sensor/Equipment/Line, `Severity` = Critical, `IsResolved` = false, `Message` describing the anomaly
- [ ] T012 [US5] Validate anomaly target entity IDs against CSV metadata at simulator startup in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — log warning and skip anomaly type if target entity not found in `sensors.csv` or `equipment.csv`; advance cycle index regardless

**Checkpoint**: Simulator injects one anomaly every 10 min (default), cycling through 4 types. Each injection writes to the target table AND the `Alerts` table. Invalid targets are skipped with warning.

---

## Phase 5: User Stories 1+2+3 — RTI Dashboard Deploy (Priority: P1)

**Goal**: Create the KQL Dashboard definition (4 tiles: Live Telemetry, Equipment Health Scorecard, Alert Timeline, OEE Benchmarking) and deploy it to the Fabric workspace via REST API.

**Independent Test (US1)**: Run the dashboard deploy script, open the dashboard in the Fabric portal, and confirm the Live Telemetry time-series chart renders sensor data.

**Independent Test (US2)**: Confirm the Equipment Health Scorecard shows 18 equipment tiles with colour-coded status indicators.

**Independent Test (US3)**: Inject an anomaly via `inject_anomalies.py`, confirm it appears in the Alert Timeline. Verify OEE bars render with threshold marker.

### Implementation for User Stories 1–3

- [ ] T013 [P] [US1] Create `ontologies/SaintGobain/dashboard/dashboard-definition.json` with 4 tiles per `specs/003-rti-dashboard-simulator/contracts/dashboard-definition.md` — include `dataSources` with template variables (`{{kqlDatabaseId}}`, `{{queryServiceUri}}`, `{{databaseName}}`), `parameters` (time range picker), `autoRefresh` (1 min), and all 4 tile queries with `visualType`, `layout`, and `visualConfig`
- [ ] T014 [US1] Create `deploy/deploy_rti_dashboard.py` — load `config.json`, read `dashboard-definition.json`, resolve template variables from config (`kqlDatabase.id`, `kqlDatabase.queryServiceUri`, `kqlDatabase.name`), Base64-encode the definition, call `fabric_helpers.create_or_update_item` with `type="KQLDashboard"` and `displayName` from `dashboard.displayName`; save returned item ID to `config.json` → `dashboard.id`; use `DefaultAzureCredential` via `fabric_helpers.get_fabric_token`
- [ ] T015 [P] [US1] Create `deploy/Deploy-RTIDashboard.ps1` PowerShell wrapper following `deploy/Deploy-OperationsAgent.ps1` pattern — accept `-OntologyPath` (default `ontologies/SaintGobain`), `-Validate` switch; validate `config.json` exists and `kqlDatabase` is configured; call `python deploy/deploy_rti_dashboard.py`; optionally run `tests/test_dashboard.py`

**Checkpoint**: Running `deploy/Deploy-RTIDashboard.ps1` creates or updates `SG-RTI-Dashboard` in the workspace with 4 functioning panels. Dashboard ID is saved to `config.json`.

---

## Phase 6: User Story 6 — E2E Integration + Validation (Priority: P1)

**Goal**: Verify the full pipeline end-to-end: simulator → KQL tables → dashboard panels. Create reusable validation scripts.

**Independent Test**: Start the simulator, deploy the dashboard, wait for the first anomaly interval, and confirm: (a) fresh telemetry in the Live Telemetry panel, (b) an alert in the Alert Timeline, (c) correct equipment status colours.

### Implementation for User Story 6

- [ ] T016 [P] [US6] Create `tests/test_simulator.py` — verify config parsing loads defaults when `simulator` section is absent; verify `generate_sensor_reading` produces values within min/max range; verify anomaly cycle rotates through 4 types; verify `--no-anomalies` flag disables injection; use `DefaultAzureCredential` for integration checks
- [ ] T017 [P] [US6] Create `tests/test_dashboard.py` — verify dashboard item exists in workspace via Fabric REST API; verify dashboard definition has expected number of tiles (4); execute each tile's KQL query independently against Eventhouse and verify non-error results; accept `--check-data` and `--check-alerts` flags for live data verification
- [ ] T018 [US6] Add E2E validation scenario to `tests/test_dashboard.py` — `--e2e` flag that checks: SensorTelemetry has rows < 5 min old, Alerts has rows < `anomaly_interval_minutes + 5` min old, EquipmentStatus has recent snapshots; outputs pass/fail summary

**Checkpoint**: `python tests/test_simulator.py` and `python tests/test_dashboard.py` both pass. E2E validation confirms data flows from simulator to dashboard.

---

## Phase 7: User Story 7 — Gradual Degradation & Shift Simulation (Priority: P2)

**Goal**: Add optional realism enhancements — gradual sensor value trending toward thresholds and day/night/weekend shift pattern adjustments.

**Independent Test**: Enable degradation in config, start simulator, confirm sensor values show upward trend over several intervals. Enable shift mode, confirm reduced value range during configured "night" hours.

### Implementation for User Story 7

- [ ] T019 [US7] Add `degradation` and `shift` config options to `simulator` section in `ontologies/SaintGobain/config.json` — `degradation.enabled` (false), `degradation.increment_per_interval` (0.5), `shift.enabled` (false), `shift.night_hours` ([22,6]), `shift.weekend_factor` (0.6)
- [ ] T020 [US7] Implement gradual degradation trending in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — when enabled, temperature sensors accumulate a per-interval increment toward the anomaly threshold; reset after anomaly fires
- [ ] T021 [US7] Implement shift pattern simulation in `ontologies/SaintGobain/simulator/telemetry_simulator.py` — when enabled, reduce mean and narrow range during night hours; apply `weekend_factor` multiplier to `OutputUnits` on Saturday/Sunday

**Checkpoint**: Degradation and shift modes work independently. Default behavior (both disabled) is identical to US4/US5.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation updates and final validation.

- [ ] T022 [P] Update `specs/003-rti-dashboard-simulator/quickstart.md` with verified deploy and run commands
- [ ] T023 [P] Update root `README.md` with 003 feature overview (dashboard + simulator section)
- [ ] T024 Run `specs/003-rti-dashboard-simulator/quickstart.md` validation end-to-end — deploy dashboard, start simulator, verify panels render, stop simulator gracefully

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup)
  └── Phase 3 (US4: Simulator Normal)  ──┐
        └── Phase 4 (US5: Anomaly Inject) ├── Phase 6 (US6: E2E Validation)
  └── Phase 5 (US1-3: Dashboard Deploy) ──┘         └── Phase 7 (US7: P2)
                                                           └── Phase 8 (Polish)
```

- **Phase 1**: No dependencies — start immediately
- **Phase 3 (US4)**: Depends on Phase 1 (config extensions)
- **Phase 4 (US5)**: Depends on Phase 3 (simulator core must be refactored first)
- **Phase 5 (US1-3)**: Depends on Phase 1 only — **can run in parallel with Phase 3 and Phase 4**
- **Phase 6 (US6)**: Depends on Phase 4 AND Phase 5 (needs both simulator and dashboard)
- **Phase 7 (US7)**: Depends on Phase 4 (simulator anomaly cycle must exist)
- **Phase 8 (Polish)**: Depends on Phase 6

### User Story Dependencies

| Story | Depends On | Can Parallel With |
|-------|-----------|-------------------|
| US4 (Simulator Normal) | Setup only | US1-3 (Dashboard) |
| US5 (Anomaly Injection) | US4 | US1-3 (Dashboard) |
| US1-3 (Dashboard Deploy) | Setup only | US4, US5 |
| US6 (E2E Validation) | US5 + US1-3 | — |
| US7 (Degradation/Shift) | US5 | — |

### Within Each Phase

- Tasks marked **[P]** can run in parallel within their phase
- Tasks without [P] depend on prior tasks in the same phase (sequential)
- Config changes (T001, T002) before any implementation

### Parallel Opportunities

**Batch 1** (after Phase 1 completes):
```
Worker A: T003 → T004 → T005 → T006 → T007 → T008  (Simulator: US4)
Worker B: T013 → T014, T015                           (Dashboard: US1-3)
```

**Batch 2** (after US4 completes):
```
Worker A: T009 → T010 → T011 → T012  (Anomaly: US5)
Worker B: (continues dashboard if not done)
```

**Batch 3** (after US5 + US1-3 complete):
```
T016, T017 in parallel → T018  (Validation: US6)
```

---

## File Map

| File | Created/Modified | Stories | Phase |
|------|-----------------|---------|-------|
| `ontologies/SaintGobain/config.json` | Modified | Setup, US1, US7 | 1, 5, 7 |
| `ontologies/SaintGobain/simulator/telemetry_simulator.py` | Modified | US4, US5, US7 | 3, 4, 7 |
| `ontologies/SaintGobain/dashboard/dashboard-definition.json` | Created | US1-3 | 5 |
| `deploy/deploy_rti_dashboard.py` | Created | US1-3 | 5 |
| `deploy/Deploy-RTIDashboard.ps1` | Created | US1-3 | 5 |
| `deploy/Start-TelemetrySimulator.ps1` | Modified | US4 | 3 |
| `tests/test_simulator.py` | Created | US6 | 6 |
| `tests/test_dashboard.py` | Created | US6 | 6 |

---

## Implementation Strategy

- **MVP**: Phase 1 + Phase 3 (US4) = config-driven simulator with `DefaultAzureCredential`
- **Demo-Ready**: + Phase 4 (US5) + Phase 5 (US1-3) = self-running dashboard + anomaly cycling
- **Validated**: + Phase 6 (US6) = automated test scripts
- **Full Feature**: + Phase 7 (US7) + Phase 8 = degradation patterns, shift simulation, documentation

**Total tasks**: 24
**P1 tasks**: 18 (T001–T018)
**P2 tasks**: 3 (T019–T021)
**Polish tasks**: 3 (T022–T024)
