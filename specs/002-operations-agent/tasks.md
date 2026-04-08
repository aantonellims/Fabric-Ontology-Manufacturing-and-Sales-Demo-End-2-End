# Tasks: Fabric Operations Agent with Microsoft Foundry Integration

**Input**: Design documents from `/specs/002-operations-agent/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅

**Tests**: Included — plan.md explicitly lists test files (`test_monitoring.py`, `test_foundry_agent.py`, `test_e2e_pipeline.py`) as deliverables.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. US1 and US2 are independent P1 stories that can be implemented in parallel.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Exact file paths included in all descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create directory structure and extend configuration for the Operations Agent layer

- [ ] T001 Create directory structure: `ontologies/SaintGobain/monitoring/` and `ontologies/SaintGobain/foundry-agent/`
- [ ] T002 Extend `ontologies/SaintGobain/config.json` with `monitoring`, `foundryAgent`, and `notifications` sections per `specs/002-operations-agent/contracts/config-extensions.md` schema

---

## Phase 2: Foundational (Definition Files)

**Purpose**: Create all configuration/definition files that deployment scripts consume. MUST complete before any user story implementation.

**⚠️ CRITICAL**: Phases 3–5 read these files at runtime — they must exist with correct schemas first.

- [ ] T003 Create anomaly rule definitions with 5 anomaly types (temperature_exceedance, excessive_downtime, oee_below_target, equipment_fault, yield_below_target), parameterized KQL query templates, default thresholds, and temperature sensor ID list (SG-SN-001, 002, 005, 011, 016, 019) in `ontologies/SaintGobain/monitoring/anomaly-rules.json` per `specs/002-operations-agent/data-model.md` AnomalyRule schema
- [ ] T004 [P] Create Foundry Agent system prompt with Saint-Gobain manufacturing domain context (5 plants, 12 lines, 18 equipment, 20 sensors), ontology relationship model (Plant→Line→Equipment→Sensor), 5 anomaly types, and structured incident response format (Context Analysis, Equipment Hierarchy, Recommended Actions, Incident Summary, Severity Assessment) in `ontologies/SaintGobain/foundry-agent/system-prompt.md` per `specs/002-operations-agent/contracts/foundry-agent-api.md` output format
- [ ] T005 [P] Create function-calling tool definitions for `query_ontology` (GQL query execution), `query_telemetry` (KQL query execution), and `get_equipment_context` (multi-hop ontology traversal) in `ontologies/SaintGobain/foundry-agent/tools.json` per `specs/002-operations-agent/contracts/foundry-agent-api.md` tool schemas
- [ ] T006 [P] Create sample alert payloads covering all 5 anomaly types with realistic SG equipment/sensor IDs and threshold-breaching values in `ontologies/SaintGobain/foundry-agent/sample-alerts.json` per `specs/002-operations-agent/contracts/alert-payload.md` schema

**Checkpoint**: All definition files exist with correct schemas — deployment scripts can now be built.

---

## Phase 3: User Story 1 — Configure Anomaly Detection Rules (Priority: P1) 🎯 MVP-A

**Goal**: Deploy KQL-based anomaly detection queries that evaluate telemetry tables and fire alerts when thresholds are breached.

**Independent Test**: Run `python deploy/deploy_monitoring.py --test-run` against KQL tables with existing telemetry data. Verify anomaly query results for threshold-breaching rows (e.g., temperature >1100°C).

### Implementation for User Story 1

- [ ] T007 [US1] Implement `deploy_monitoring.py` scaffold — load `config.json`, authenticate via `DefaultAzureCredential`, validate KQL database and tables (SensorTelemetry, EquipmentStatus, ProductionMetrics) exist in Eventhouse in `deploy/deploy_monitoring.py`
- [ ] T008 [US1] Implement FACT_INCIDENTS Delta table creation in Lakehouse via Fabric REST API with schema from `specs/002-operations-agent/data-model.md` (IncidentId, Timestamp, AnomalyType, Severity, EquipmentId, PlantId, LineId, TriggeringValue, Threshold, AgentAnalysis, RecommendedActions, IncidentSummary, ResolutionStatus, AgentResponseTimeMs, CreatedAt) in `deploy/deploy_monitoring.py`
- [ ] T009 [US1] Implement KQL anomaly query execution — load `anomaly-rules.json`, parameterize queries with thresholds and evaluation window, execute each against KQL database via Kusto REST API, collect anomaly results in `deploy/deploy_monitoring.py`
- [ ] T010 [US1] Implement entity resolution — map SensorId→EquipmentId (from `ontologies/SaintGobain/data/sensors.csv`), resolve EquipmentId→LineId→PlantId via ontology GQL API, build enriched AlertPayload per `specs/002-operations-agent/contracts/alert-payload.md` in `deploy/deploy_monitoring.py`
- [ ] T011 [US1] Add `--test-run` flag to execute one anomaly detection cycle, print results (anomalies found or "all clear"), and exit without triggering the Foundry Agent in `deploy/deploy_monitoring.py`
- [ ] T012 [US1] Add idempotency — skip FACT_INCIDENTS creation if table exists, handle re-deployment without duplication in `deploy/deploy_monitoring.py`

**Checkpoint**: `python deploy/deploy_monitoring.py --test-run` successfully evaluates all 5 anomaly types against KQL tables and prints results. FACT_INCIDENTS table exists in Lakehouse.

---

## Phase 4: User Story 2 — Deploy Foundry Agent with Ontology Tools (Priority: P1) 🎯 MVP-B

**Goal**: Deploy a Microsoft Foundry prompt agent with function-calling tools that can analyze anomaly alerts using ontology context.

**Independent Test**: Run `python deploy/deploy_foundry_agent.py` then `python tests/test_foundry_agent.py` — invoke agent with a sample alert and verify structured response.

**Note**: This phase has NO dependency on Phase 3. US1 and US2 can be implemented in parallel.

### Implementation for User Story 2

- [ ] T013 [P] [US2] Implement `deploy_foundry_agent.py` scaffold — load `config.json` for `foundryAgent.projectEndpoint`, authenticate via `DefaultAzureCredential`, instantiate `AIProjectClient` from `azure-ai-projects` in `deploy/deploy_foundry_agent.py`
- [ ] T014 [US2] Implement agent creation — load system prompt from `ontologies/SaintGobain/foundry-agent/system-prompt.md`, load tool definitions from `ontologies/SaintGobain/foundry-agent/tools.json`, call `client.agents.create_agent()` with model from config in `deploy/deploy_foundry_agent.py`
- [ ] T015 [US2] Implement idempotent agent management — list existing agents, update if agent with matching name exists, create only if new; handle `foundryAgent.agentId` being populated from prior run in `deploy/deploy_foundry_agent.py`
- [ ] T016 [US2] Save created/updated agent ID to `config.json` `foundryAgent.agentId` field after successful deployment in `deploy/deploy_foundry_agent.py`
- [ ] T017 [US2] Create `test_foundry_agent.py` — load sample alert from `sample-alerts.json`, invoke agent via SDK (create thread, post message, run, poll), validate response contains Context Analysis + Recommended Actions + Incident Summary sections in `tests/test_foundry_agent.py`

**Checkpoint**: Foundry Agent deployed in Azure AI Foundry. `python tests/test_foundry_agent.py` returns a structured incident response for a sample alert. Agent ID stored in `config.json`.

---

## Phase 5: User Story 3 — Connect Anomaly Detection to Foundry Agent (Priority: P1)

**Goal**: Build the trigger pipeline that connects anomaly detection (US1) to the Foundry Agent (US2) for end-to-end automated incident response.

**Independent Test**: Ingest anomalous telemetry (Temperature=1200°C) into KQL, run `python tests/test_e2e_pipeline.py`, verify full chain: detection → trigger → agent analysis → FACT_INCIDENTS row.

**⚠️ Depends on**: Phase 3 (US1) and Phase 4 (US2) must both be complete.

### Implementation for User Story 3

- [ ] T018 [P] [US3] Implement `query_ontology` tool handler — execute GQL queries against Fabric Ontology API (`POST /workspaces/{wsId}/graphqlapis/{ontologyId}/graphql`), return JSON result to agent in `deploy/deploy_trigger.py`
- [ ] T019 [P] [US3] Implement `query_telemetry` tool handler — execute KQL queries against Kusto query endpoint (`POST {queryServiceUri}/v1/rest/query`), return JSON table result to agent in `deploy/deploy_trigger.py`
- [ ] T020 [US3] Implement `get_equipment_context` tool handler — execute multi-hop GQL traversal (Equipment→Line→Plant + sensors + siblings), return structured context JSON in `deploy/deploy_trigger.py`
- [ ] T021 [US3] Implement `monitor_and_trigger` core loop — run anomaly queries (reuse `deploy_monitoring.py` logic), build AlertPayload for each anomaly, create agent thread via `AIProjectClient`, post alert message, enter function-calling loop (poll run status, execute requested tool calls, submit results back), collect final agent response in `deploy/deploy_trigger.py`
- [ ] T022 [US3] Implement incident report parsing — extract Context Analysis, Recommended Actions (as JSON array), Incident Summary from agent markdown response; handle unparseable responses with fallback values in `deploy/deploy_trigger.py`
- [ ] T023 [US3] Implement FACT_INCIDENTS writer — construct Delta table row from parsed incident report + AlertPayload metadata (IncidentId=UUID, ResolutionStatus="open", AgentResponseTimeMs=measured latency), write to Lakehouse via Fabric REST API in `deploy/deploy_trigger.py`
- [ ] T024 [US3] Implement retry and overflow logic — 3 retries with exponential backoff (1s, 2s, 4s) for agent invocation failures; cap at 10 anomalies per run with overflow logging; 60s agent timeout in `deploy/deploy_trigger.py`
- [ ] T025 [US3] Implement Fabric Notebook + Data Pipeline deployment — create Notebook item with embedded `monitor_and_trigger` code via Fabric REST API, create Data Pipeline with Notebook activity on configurable schedule (`monitoring.scheduleMinutes`), save `pipelineId` and `notebookId` to `config.json` in `deploy/deploy_trigger.py`
- [ ] T026 [US3] Create `Deploy-OperationsAgent.ps1` — PowerShell orchestration wrapper that runs `deploy_foundry_agent.py`, `deploy_monitoring.py`, `deploy_trigger.py` in sequence with error handling, accepts `-OntologyPath` parameter, follows patterns from existing `deploy/Deploy-Infrastructure.ps1` in `deploy/Deploy-OperationsAgent.ps1`
- [ ] T027 [US3] Create `test_e2e_pipeline.py` — ingest anomalous telemetry (Temperature=1200°C for SG-SN-001) into KQL, execute `monitor_and_trigger` once, verify: anomaly detected, agent invoked, response parsed, FACT_INCIDENTS row created with correct EquipmentId/PlantId/Severity in `tests/test_e2e_pipeline.py`

**Checkpoint**: Full pipeline works end-to-end. `python tests/test_e2e_pipeline.py` passes. `Deploy-OperationsAgent.ps1 -OntologyPath "ontologies/SaintGobain"` deploys everything in one command.

---

## Phase 6: User Story 4 — Configure Alert Thresholds (Priority: P2)

**Goal**: Make anomaly detection thresholds configurable via `config.json` with validation and sensible defaults.

**Independent Test**: Modify `temperature_max` to `1050` in config.json, re-run `python deploy/deploy_monitoring.py --test-run`, verify the lower threshold is applied (more anomalies detected).

- [ ] T028 [US4] Implement threshold validation in `deploy_monitoring.py` — `temperature_max` > 0, `oee_min` and `yield_min` between 0.0–1.0, `downtime_max_minutes` > 0, `fault_statuses` non-empty list; fail with descriptive error on invalid values in `deploy/deploy_monitoring.py`
- [ ] T029 [US4] Implement threshold merging — read `config.json` `monitoring.thresholds`, override `anomaly-rules.json` `defaultThreshold` values where configured, fall back to defaults when `monitoring.thresholds` section is absent in `deploy/deploy_monitoring.py`
- [ ] T030 [US4] Add descriptive error messages showing expected ranges and current invalid value for each threshold validation failure in `deploy/deploy_monitoring.py`

**Checkpoint**: Thresholds from `config.json` override defaults. Invalid values produce clear errors. Missing thresholds section uses sensible defaults.

---

## Phase 7: User Story 5 — Foundry Agent Notifications (Priority: P3)

**Goal**: Send Teams/email notifications for high-severity incidents processed by the Foundry Agent.

**Independent Test**: Set `notifications.enabled=true` and `teamsWebhookUrl` to a test webhook, trigger a high-severity anomaly, verify webhook receives POST.

- [ ] T031 [US5] Implement Teams webhook notification sender — POST incident summary + severity + equipment context to configured `notifications.teamsWebhookUrl` for incidents meeting `minSeverity` threshold in `deploy/deploy_trigger.py`
- [ ] T032 [US5] Implement notification gating — skip if `notifications.enabled=false` or no channels configured; only send for severity ≥ `notifications.minSeverity` (high, critical) in `deploy/deploy_trigger.py`
- [ ] T033 [US5] Implement notification failure isolation — catch and log notification delivery errors without blocking the incident persistence pipeline in `deploy/deploy_trigger.py`

**Checkpoint**: High-severity anomalies send Teams notifications. Low-severity anomalies do not. Notification failures are logged but don't break the pipeline.

---

## Phase 8: User Story 6 — Incident Report Persistence (Priority: P3)

**Goal**: Ensure incident reports are correctly persisted with full metadata and are queryable for audit trail.

**Independent Test**: Trigger multiple anomaly types, query FACT_INCIDENTS table, verify all reports exist with correct schema and are filterable.

**Note**: Core persistence is implemented in Phase 5 (T023). This phase adds validation and queryability verification.

- [ ] T034 [US6] Add schema validation assertions to `test_e2e_pipeline.py` — verify FACT_INCIDENTS row contains all columns from `specs/002-operations-agent/data-model.md` IncidentReport schema with correct types and non-null required fields in `tests/test_e2e_pipeline.py`
- [ ] T035 [US6] Add query assertions to `test_e2e_pipeline.py` — verify incidents are filterable by Severity, AnomalyType, PlantId, and Timestamp range via KQL or Lakehouse SQL in `tests/test_e2e_pipeline.py`

**Checkpoint**: FACT_INCIDENTS table contains well-formed incident rows with all required fields. Reports are queryable by severity, type, plant, and time range.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Operational readiness, documentation verification, and success criteria validation.

- [ ] T036 [P] Add structured logging to all deploy scripts — timestamp, operation name, resource ID, success/failure status for each API call in `deploy/deploy_foundry_agent.py`, `deploy/deploy_monitoring.py`, `deploy/deploy_trigger.py`
- [ ] T037 [P] Create `test_monitoring.py` — validate all 5 KQL anomaly queries return expected results with known telemetry data (no false positives on normal data, correct detection on threshold-breaching data) in `tests/test_monitoring.py`
- [ ] T038 Validate `specs/002-operations-agent/quickstart.md` — verify all commands, script names, parameter names, and step order match actual implementation
- [ ] T039 Run full deployment via `Deploy-OperationsAgent.ps1 -OntologyPath "ontologies/SaintGobain"` and verify success criteria SC-001 through SC-007
- [ ] T040 Verify idempotency — re-run `Deploy-OperationsAgent.ps1` on a fully deployed environment and confirm zero errors, no duplicate resources (SC-005)

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1: Setup ──────────► Phase 2: Foundational
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
          Phase 3: US1 (P1)      Phase 4: US2 (P1)   ← PARALLEL
          Anomaly Detection      Foundry Agent
                    │                       │
                    └───────────┬───────────┘
                                ▼
                      Phase 5: US3 (P1)
                      Integration Pipeline
                                │
                    ┌───────────┼───────────┐
                    ▼           ▼           ▼
          Phase 6: US4   Phase 7: US5  Phase 8: US6   ← PARALLEL
          Thresholds     Notifications  Persistence
                    │           │           │
                    └───────────┼───────────┘
                                ▼
                      Phase 9: Polish
```

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — creates definition files consumed by all scripts
- **US1 + US2 (Phases 3–4)**: Both depend on Phase 2; **independent of each other — can run in parallel**
- **US3 (Phase 5)**: Depends on BOTH US1 and US2 (integration layer)
- **US4, US5, US6 (Phases 6–8)**: All depend on US3; independent of each other — can run in parallel
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational only — no dependency on other stories
- **US2 (P1)**: After Foundational only — no dependency on other stories
- **US3 (P1)**: Depends on US1 + US2 (bridges detection to agent)
- **US4 (P2)**: Enhances US1 — adds validation/merging to `deploy_monitoring.py`
- **US5 (P3)**: Enhances US3 — adds notification to `deploy_trigger.py`
- **US6 (P3)**: Validates US3 — adds persistence assertions to `test_e2e_pipeline.py`

### Within Each User Story

- Definition files before deployment scripts
- Core logic before idempotency/error handling
- Implementation before tests
- Deploy scripts before orchestration wrapper

### Parallel Opportunities

- T004, T005, T006 can run in parallel (Phase 2 — different files)
- **Phase 3 (US1) and Phase 4 (US2) can run entirely in parallel** (different deploy scripts, no shared code)
- T018 and T019 can run in parallel (Phase 5 — independent tool handlers)
- T031, T032, T033 are sequential within US5 but **Phases 6–8 can run in parallel** across user stories
- T036 and T037 can run in parallel (Phase 9 — different files)

---

## Parallel Examples

### Phases 3 + 4 in Parallel (US1 + US2)

```bash
# Developer A: Anomaly Detection (Phase 3)
# T007 → T008 → T009 → T010 → T011 → T012
python deploy/deploy_monitoring.py --test-run  # validate

# Developer B: Foundry Agent (Phase 4) — same time
# T013 → T014 → T015 → T016 → T017
python tests/test_foundry_agent.py  # validate
```

### Phase 2 Parallel Tasks

```bash
# All at once (different files):
# T004: foundry-agent/system-prompt.md
# T005: foundry-agent/tools.json
# T006: foundry-agent/sample-alerts.json
```

---

## Implementation Strategy

### MVP First (US1 + US2 + US3)

1. Complete Phase 1: Setup (config extension)
2. Complete Phase 2: Foundational (definition files)
3. Complete Phase 3: US1 — Anomaly Detection ← can parallel with Phase 4
4. Complete Phase 4: US2 — Foundry Agent ← can parallel with Phase 3
5. Complete Phase 5: US3 — Integration Pipeline
6. **STOP and VALIDATE**: Run `Deploy-OperationsAgent.ps1`, then `test_e2e_pipeline.py`
7. Deploy/demo: Full detection → agent → response pipeline working

### Incremental Delivery

1. Setup + Foundational → Definition files ready
2. Add US1 → Test anomaly detection independently with `--test-run` → Anomalies detected ✓
3. Add US2 → Test agent independently with `test_foundry_agent.py` → Agent responds ✓
4. Add US3 → Test E2E pipeline → Full automation working ✓ **(MVP complete!)**
5. Add US4 → Configurable thresholds → Environment flexibility ✓
6. Add US5 → Teams notifications → Operations escalation ✓
7. Add US6 → Persistence validation → Audit trail verified ✓

### Key Files by User Story

| User Story | Primary File | Supporting Files |
|------------|-------------|-----------------|
| US1 | `deploy/deploy_monitoring.py` | `monitoring/anomaly-rules.json`, `data/sensors.csv` |
| US2 | `deploy/deploy_foundry_agent.py` | `foundry-agent/system-prompt.md`, `tools.json` |
| US3 | `deploy/deploy_trigger.py` | `deploy/Deploy-OperationsAgent.ps1` |
| US4 | `deploy/deploy_monitoring.py` (additions) | `config.json` |
| US5 | `deploy/deploy_trigger.py` (additions) | `config.json` |
| US6 | `tests/test_e2e_pipeline.py` (additions) | — |

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Existing `config.json` is EXTENDED only — existing keys (workspace, lakehouse, eventhouse, etc.) are NOT modified (FR-017)
- All scripts follow existing patterns: Python for API calls, PowerShell for orchestration, `DefaultAzureCredential` for auth (FR-016)
- All scripts are idempotent — safe to re-run (FR-018)
- KQL queries use actual column names (Value, Status, RunHours, OEE, DefectRate), NOT ontology property names — see research.md Decision 4
- Temperature sensor IDs derived from `sensors.csv` SensorType="Temperature": SG-SN-001, 002, 005, 011, 016, 019 — see research.md Decision 6
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
