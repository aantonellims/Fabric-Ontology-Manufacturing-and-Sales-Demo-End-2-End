# Tasks: Fabric Operations Agent → Power Automate → Azure Function Wrapper → Foundry Agent

**Input**: Design documents from `/specs/002-operations-agent/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md, contracts/ (alert-payload.md, azure-function-wrapper.md, config-extensions.md, foundry-agent-api.md, operations-agent-def.md)

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Exact file paths included in descriptions

## Deployment Order Constraint

Per `plan.md`, deployment must follow: **Foundry Agent → Azure Function Wrapper → Operations Agent → Power Automate (manual)**. Task phases respect this ordering.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create folder structure, extend config, establish project skeleton

- [ ] T001 Create directory structure: `agent_wrapper/`, `ontologies/SaintGobain/operations-agent/`, `ontologies/SaintGobain/foundry-agent/`
- [ ] T002 Extend `ontologies/SaintGobain/config.json` with `operationsAgent`, `foundryAgent`, and `agentWrapper` sections per `specs/002-operations-agent/contracts/config-extensions.md`
- [ ] T003 [P] Add `agent_wrapper/.gitignore` excluding `local.settings.json` and `__pycache__/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared artifacts consumed by multiple user stories — MUST complete before implementation phases

**⚠️ CRITICAL**: Foundry Agent artifacts and Azure Function scaffolding are needed by both US3 (deploy) and US1/US4 (integration).

- [ ] T004 [P] Create `agent_wrapper/requirements.txt` with dependencies: `azure-functions`, `azure-ai-projects`, `azure-identity`, `requests`
- [ ] T005 [P] Create `agent_wrapper/host.json` with Azure Functions v4 config and 60-second function timeout
- [ ] T006 [P] Create `ontologies/SaintGobain/foundry-agent/system-prompt.md` — Saint-Gobain manufacturing domain context, ontology entity model (Plant→Line→Equipment→Sensor), relationship types, 5 anomaly types, structured output format specification per `specs/002-operations-agent/contracts/foundry-agent-api.md`
- [ ] T007 [P] Create `ontologies/SaintGobain/foundry-agent/tools.json` — 3 function-calling tool definitions (`query_ontology`, `query_telemetry`, `get_equipment_context`) with JSON schemas per `specs/002-operations-agent/contracts/foundry-agent-api.md`

**Checkpoint**: Foundational artifacts ready — user story implementation can begin

---

## Phase 3: User Story 3 — Deploy Foundry Agent + Azure Function Wrapper (Priority: P1) 🎯 MVP

**Goal**: Deploy the Foundry prompt agent in Azure AI Foundry and the Azure Function Wrapper that bridges Power Automate to the agent's async conversation API. This is deployed first per the deployment order (wrapper needs agent ID; Operations Agent chain needs wrapper URL).

**Independent Test**: Deploy the Foundry Agent, then invoke it directly via the wrapper's HTTP endpoint with a sample AlertPayload. Verify it returns a structured response with ontology context, root cause analysis, and corrective actions.

### Foundry Agent Deployment

- [ ] T008 [US3] Implement `deploy/deploy_foundry_agent.py` — create prompt agent via `azure-ai-projects` `AgentsClient`, load system prompt from `ontologies/SaintGobain/foundry-agent/system-prompt.md`, load tool definitions from `tools.json`, configure model from `config.json` → `foundryAgent.model`, save `foundryAgent.agentId` to `config.json`. Idempotent: update in place if agent exists. Use `DefaultAzureCredential`. (FR-011, FR-013)

### Azure Function Wrapper

- [ ] T009 [P] [US3] Implement `agent_wrapper/tool_handlers.py` — 3 tool handler functions per `specs/002-operations-agent/contracts/azure-function-wrapper.md`: (1) `query_ontology`: POST to Fabric GQL API with `DefaultAzureCredential` (scope `https://api.fabric.microsoft.com/.default`); (2) `query_telemetry`: POST to KQL Management API with `DefaultAzureCredential` (scope `https://kusto.kusto.windows.net/.default`); (3) `get_equipment_context`: multi-hop GQL traversal (equipment → line → plant → siblings → sensors). Each handler returns JSON; on failure returns `{"error": "..."}`. (FR-010)
- [ ] T010 [US3] Implement `agent_wrapper/function_app.py` — HTTP-triggered Azure Function (`POST /api/invoke`). Implements the Foundry Agent invoke loop: create thread → add message (AlertPayload JSON) → create run → poll status → if `requires_action` dispatch to `tool_handlers` → submit tool outputs → poll until complete → return structured response. Timeout at 55s returns 408. Error returns 500. Success returns `{"status": "completed", "agentResponseTimeMs": N, "response": "..."}`. (FR-008, FR-009)
- [ ] T011 [US3] Implement `deploy/deploy_agent_wrapper.py` — deploy Azure Function App via `az functionapp create` CLI (or reuse existing), deploy `agent_wrapper/` code via `az functionapp deployment source config-zip`, configure app settings (FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_AGENT_ID, FABRIC_WORKSPACE_ID, FABRIC_ONTOLOGY_ID, KQL_QUERY_URI, KQL_DATABASE_NAME from `config.json`), enable managed identity, save `agentWrapper.functionUrl` to `config.json`. Idempotent: redeploy overwrites. (FR-018, FR-020)

### Verification

- [ ] T012 [P] [US3] Create `tests/test_foundry_agent.py` — direct Foundry Agent invocation test via `AgentsClient` (bypasses wrapper): create thread, add sample alert message, create run, poll to completion, assert response contains structured sections (Context Analysis, Equipment Hierarchy, Root Cause, Actions)
- [ ] T013 [US3] Create `tests/test_agent_wrapper.py` — HTTP integration test: POST sample AlertPayload to wrapper endpoint, assert 200 response with `status: "completed"` and non-empty `response` field. Test error path with invalid payload.

**Checkpoint**: Foundry Agent deployed, wrapper functional — can invoke the intelligence layer independently via HTTP

---

## Phase 4: User Story 1 — Deploy Fabric Operations Agent (Priority: P1)

**Goal**: Deploy a Fabric Operations Agent RTI item that monitors KQL telemetry and triggers a Power Automate action when anomalies are detected.

**Independent Test**: Deploy the Operations Agent via REST API, verify it appears in the workspace with correct `Configurations.json` (goals, instructions, KQL data source, PowerAutomateAction).

- [ ] T014 [US1] Implement `deploy/deploy_operations_agent.py` — generate `Configurations.json` with manufacturing goals (5 goals), monitoring instructions (5 anomaly types with default thresholds referencing KQL table schemas: SensorTelemetry, EquipmentStatus, ProductionMetrics), `dataSources` pointing to KQL database ID from `config.json`, `PowerAutomateAction` with parameters (EquipmentId, AnomalyType, Value, Threshold, Severity), `shouldRun` from config, optional `recipient`. Create item via `POST /workspaces/{wsId}/items` with `type: OperationsAgent`. Idempotent: find existing by displayName → `updateDefinition`. Save `operationsAgent.id` to `config.json`. Use `DefaultAzureCredential`. (FR-001, FR-002, FR-003, FR-004, FR-016, FR-018, FR-020)
- [ ] T015 [P] [US1] Write generated `Configurations.json` to `ontologies/SaintGobain/operations-agent/Configurations.json` at deploy time for reference and version control per `specs/002-operations-agent/contracts/operations-agent-def.md`
- [ ] T016 [US1] Create `tests/test_operations_agent.py` — verify Operations Agent item exists in workspace via `GET /workspaces/{wsId}/items?type=OperationsAgent`, assert displayName matches, assert definition contains expected goals count, KQL database data source, and PowerAutomateAction. (FR-019)

**Checkpoint**: Operations Agent deployed and monitoring KQL data. Ready for Power Automate connection.

---

## Phase 5: User Story 2 — Configure Power Automate Custom Action (Priority: P1, Manual Setup)

**Goal**: Power Automate flow bridges Operations Agent triggers to the Azure Function Wrapper. This is a one-time manual setup documented in the quickstart.

**Independent Test**: Trigger the flow manually with sample parameters, verify it calls the wrapper URL and returns a response.

- [ ] T017 [US2] Verify `specs/002-operations-agent/quickstart.md` Step 5 documents: (a) how to copy the Operations Agent connection string from Fabric portal, (b) creating an Automated cloud flow with the Fabric Activator trigger, (c) pasting the connection string, (d) adding the HTTP POST action to the wrapper URL with AlertPayload JSON body including `utcNow()` timestamp, (e) optional follow-up actions (Teams post, incident log). (FR-005, FR-006, FR-007)
- [ ] T018 [US2] Ensure `deploy/deploy_operations_agent.py` prints the connection string retrieval instructions and wrapper URL after successful deployment to guide the manual Power Automate setup

**Checkpoint**: Power Automate flow configured — full chain from Operations Agent → wrapper → Foundry Agent is wired.

---

## Phase 6: User Story 4 — End-to-End Pipeline Validation (Priority: P1)

**Goal**: Validate the complete chain: anomalous telemetry → Operations Agent detection → Power Automate → Azure Function Wrapper → Foundry Agent analysis → structured response.

**Independent Test**: Ingest a SensorTelemetry row with Temperature=1200°C, verify the full chain fires and the Foundry Agent produces a response with ontology context.

- [ ] T019 [US4] Implement `deploy/Deploy-OperationsAgent.ps1` — PowerShell orchestrator that calls `deploy/deploy_foundry_agent.py`, then `deploy/deploy_agent_wrapper.py`, then `deploy/deploy_operations_agent.py` in deployment order. Accept `-OntologyPath` parameter. Print summary with component URLs and next-step instructions for manual Power Automate setup. (FR-018)
- [ ] T020 [US4] Create `tests/test_e2e_pipeline.py` — inject anomalous telemetry (Temperature=1200°C for SG-SN-005) into KQL via the existing ingestion pattern, then: (1) call wrapper directly with the expected AlertPayload to verify Foundry Agent response, (2) verify response contains equipment hierarchy resolution for SG-EQ-003 (Coating Robot C1 → Coating Line A → Isover Chemille), root cause analysis, and corrective actions. Assert end-to-end wrapper response < 60 seconds.

**Checkpoint**: Full pipeline validated. Demo-ready (pending PA manual setup).

---

## Phase 7: User Story 5 — Configure Alert Thresholds & Agent Goals (Priority: P2)

**Goal**: Make thresholds configurable via `config.json` so different plants or domains can reuse the Operations Agent pattern without code changes.

**Independent Test**: Set custom thresholds in `config.json`, redeploy, verify `Configurations.json` instructions reflect the new thresholds.

- [ ] T021 [US5] Extend `deploy/deploy_operations_agent.py` to read thresholds from `config.json` → `operationsAgent.thresholds` (temperature_max, downtime_max_minutes, oee_min, yield_min, fault_statuses). Apply sensible defaults when the section or individual keys are missing: temperature_max=1100, downtime_max_minutes=150, oee_min=0.75, yield_min=0.85, fault_statuses=["Fault","Maintenance"]. (FR-014)
- [ ] T022 [US5] Add config validation in `deploy/deploy_operations_agent.py` — temperature_max > 0, oee_min between 0.0–1.0, yield_min between 0.0–1.0, downtime_max_minutes > 0. Fail with descriptive error on invalid values. Also validate `kqlDatabase.id` exists. (FR-014, contracts/config-extensions.md validation rules)
- [ ] T023 [US5] Parameterize the `instructions` string template in `deploy/deploy_operations_agent.py` to interpolate configured threshold values into the monitoring instructions (e.g., "Alert when Value > {temperature_max} for temperature sensors")

**Checkpoint**: Thresholds are configurable. Redeployment with new values updates the agent's behavior.

---

## Phase 8: User Story 6 — Foundry Agent Multi-System Actions (Priority: P3)

**Goal**: Extend the Foundry Agent to log incidents, generate work orders, and send Teams adaptive cards — enabling fully automated incident response.

**Independent Test**: Invoke the wrapper with a critical alert, verify an incident record is written to `FACT_INCIDENTS` and the response includes a work order payload.

- [ ] T024 [P] [US6] Add incident logging in `agent_wrapper/function_app.py` — after receiving the Foundry Agent's completed response, write a row to the Lakehouse `FACT_INCIDENTS` Delta table via the Fabric Lakehouse API (IncidentId, Timestamp, AnomalyType, Severity, EquipmentId, PlantId, LineId, TriggeringValue, ThresholdValue, AgentAnalysis, RecommendedActions, IncidentSummary) per `specs/002-operations-agent/data-model.md`. (FR-012)
- [ ] T025 [P] [US6] Extend `ontologies/SaintGobain/foundry-agent/system-prompt.md` — add instructions for generating work order payloads (equipment ID, line, plant, maintenance type, priority, estimated duration, description from root cause) and structured incident reports suitable for persistence
- [ ] T026 [US6] Add Teams adaptive card formatting capability — when Severity is "critical", the wrapper or PA flow formats the Foundry Agent's incident summary as a Teams adaptive card JSON payload per acceptance scenario US6-3

**Checkpoint**: Full multi-system incident response — detection, analysis, logging, notification, work order recommendation.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, cleanup, and validation across all components

- [ ] T027 [P] Update `README.md` with 002-operations-agent deployment instructions and architecture diagram reference
- [ ] T028 [P] Verify all deploy scripts follow existing patterns: `--ontology-path` argument, `DefaultAzureCredential`, config load/save, idempotent create-or-update
- [ ] T029 Run `specs/002-operations-agent/quickstart.md` end-to-end validation — execute Steps 1–8 on a fresh environment to confirm documentation accuracy

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1 (Setup) ──► Phase 2 (Foundational) ──┬──► Phase 3 (US3: Foundry + Wrapper)
                                               │          │
                                               │          ▼
                                               │   Phase 4 (US1: Operations Agent)
                                               │          │
                                               │          ▼
                                               │   Phase 5 (US2: Power Automate — manual)
                                               │          │
                                               │          ▼
                                               │   Phase 6 (US4: E2E Validation)
                                               │
                                               ├──► Phase 7 (US5: Thresholds) — can start after Phase 4
                                               │
                                               └──► Phase 8 (US6: Multi-System Actions) — can start after Phase 3
                                               
Phase 9 (Polish) ──► after all desired phases complete
```

### Deployment Order (Within Phases 3–5)

1. **Foundry Agent** (T008) → must exist before wrapper deployment
2. **Azure Function Wrapper** (T009–T011) → must exist before PA can call it
3. **Operations Agent** (T014) → can be created independently, but PA setup needs wrapper URL
4. **Power Automate** (T017–T018) → manual, needs both Operations Agent connection string and wrapper URL

### User Story Dependencies

- **US3 (Foundry + Wrapper)**: Can start after Phase 2 — **no dependencies on other stories**
- **US1 (Operations Agent)**: Can start after Phase 2 — independent, but deploy order suggests after US3
- **US2 (Power Automate)**: Depends on US1 (connection string) and US3 (wrapper URL)
- **US4 (E2E Validation)**: Depends on US1, US2, US3 all deployed
- **US5 (Thresholds)**: Depends on US1 (extends deploy script) — can proceed independently of US3
- **US6 (Multi-System Actions)**: Depends on US3 (extends wrapper and prompt)

### Parallel Opportunities

- **Phase 2**: All 4 tasks (T004–T007) run in parallel — different files, no dependencies
- **Phase 3**: T009 (tool_handlers.py) in parallel with T008 (deploy_foundry_agent.py); T012 in parallel with T013
- **Phase 4**: T015 in parallel with T014/T016
- **Phase 7**: T021 and T022 can proceed in parallel (different concerns in same file — apply sequentially)
- **Phase 8**: T024 and T025 in parallel (different files)
- **Phase 9**: T027 and T028 in parallel

---

## Parallel Example: Phase 3 (US3)

```bash
# Batch 1 — Agent deploy & tool handlers (parallel, different files):
Task T008: "Implement deploy/deploy_foundry_agent.py"
Task T009: "Implement agent_wrapper/tool_handlers.py"

# Batch 2 — Wrapper app (depends on T009 for imports):
Task T010: "Implement agent_wrapper/function_app.py"

# Batch 3 — Wrapper deploy (depends on T008 agent ID + T010 code):
Task T011: "Implement deploy/deploy_agent_wrapper.py"

# Batch 4 — Tests (parallel, different files):
Task T012: "Create tests/test_foundry_agent.py"
Task T013: "Create tests/test_agent_wrapper.py"
```

---

## Implementation Strategy

### MVP First (Phase 1 → Phase 2 → Phase 3 → Phase 4)

1. Complete Phase 1: Setup — config extensions, folder structure
2. Complete Phase 2: Foundational — shared artifacts (system prompt, tools, host.json)
3. Complete Phase 3: US3 — Foundry Agent + Azure Function Wrapper deployed and testable
4. Complete Phase 4: US1 — Operations Agent deployed with default thresholds
5. **STOP and VALIDATE**: Test wrapper directly with `curl` / `test_agent_wrapper.py`
6. Manual: Wire Power Automate (Phase 5 / US2)
7. Validate E2E (Phase 6 / US4)

### Incremental Delivery

1. Setup + Foundational → skeleton ready
2. US3 (Foundry + Wrapper) → intelligence layer testable independently → **Demo: "Foundry Agent analyzes an alert"**
3. US1 (Operations Agent) → monitoring active → **Demo: "Agent detects anomaly in KQL"**
4. US2 (Power Automate) → chain wired → **Demo: "Full pipeline from anomaly to analysis"**
5. US4 (E2E) → validated → **Demo: "End-to-end with telemetry injection"**
6. US5 (Thresholds) → configurable → **Reuse: "Different plant, different thresholds"**
7. US6 (Actions) → full automation → **Demo: "Incident logged, work order created"**

---

## Summary

| Metric | Count |
|--------|-------|
| **Total tasks** | 29 |
| **Setup** | 3 (T001–T003) |
| **Foundational** | 4 (T004–T007) |
| **US3 (Foundry + Wrapper, P1)** | 6 (T008–T013) |
| **US1 (Operations Agent, P1)** | 3 (T014–T016) |
| **US2 (Power Automate, P1)** | 2 (T017–T018) |
| **US4 (E2E Validation, P1)** | 2 (T019–T020) |
| **US5 (Thresholds, P2)** | 3 (T021–T023) |
| **US6 (Multi-System Actions, P3)** | 3 (T024–T026) |
| **Polish** | 3 (T027–T029) |
| **Parallel opportunities** | 12 tasks marked [P] |
| **Suggested MVP scope** | Phase 1 + 2 + 3 + 4 (16 tasks) |

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Power Automate (US2) is a **documented manual step** — no deploy script
- Deployment order: Foundry Agent → Wrapper → Operations Agent → PA (manual)
- All deploy scripts use `DefaultAzureCredential` and `--ontology-path` argument
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
