# Tasks: Fabric Operations Agent → Power Automate → Microsoft Foundry Agent

**Input**: Design documents from `/specs/002-operations-agent/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Extend config.json and create shared artifacts used by all stories

- [x] T001 Extend `ontologies/SaintGobain/config.json` with `operationsAgent` and `foundryAgent` sections per `contracts/config-extensions.md` (set null IDs, default thresholds, placeholder `projectEndpoint`)
- [x] T002 [P] Create Foundry Agent system prompt in `ontologies/SaintGobain/foundry-agent/system-prompt.md` — include Saint-Gobain domain context, ontology entity model (Plant→Line→Equipment→Sensor), 5 anomaly types, structured response format (Context Analysis, Equipment Hierarchy, Root Cause, Actions, KB References, Summary, Severity), and instructions to always query the Fabric Data Agent AND search the knowledge base before recommending actions
- [x] T003 [P] Verify 8 KB articles exist in `ontologies/SaintGobain/foundry-agent/knowledge/` (KB-001 through KB-008) — confirm each has equipment-specific resolution procedures, root cause checklists, and historical incidents per `research.md` Decision 5

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared deployment infrastructure and helpers — MUST complete before user story scripts

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 Extract Fabric REST API helpers (get workspace token, find item by type+name, create-or-update item with Base64-encoded definition) into reusable functions — follow patterns from existing `deploy/deploy_ontology_definition.py` and `deploy/deploy_data_agent.py`
- [x] T005 [P] Add config validation function shared by both deploy scripts: validate `kqlDatabase.id` exists, validate `operationsAgent.thresholds` (temperature_max >0, oee_min/yield_min 0.0–1.0, downtime_max_minutes >0), validate `foundryAgent.projectEndpoint` is a URL and `foundryAgent.model` is non-empty — fail with descriptive error per spec edge case

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Deploy Fabric Operations Agent (Priority: P1) 🎯 MVP

**Goal**: Deploy a Fabric Operations Agent item (`type: OperationsAgent`) that monitors the KQL database for anomalies and triggers a Power Automate custom action.

**Independent Test**: Run `deploy/deploy_operations_agent.py`, then verify the item exists in the workspace with correct `Configurations.json` (goals, instructions, dataSources, actions).

### Implementation for User Story 1

- [x] T006 [US1] Create `deploy/deploy_operations_agent.py` — main deploy script that:
  1. Reads `ontologies/SaintGobain/config.json` for workspace ID, KQL database ID, and thresholds
  2. Validates config (call shared validation from T005)
  3. Generates `Configurations.json` dict with: `goals` (array of 4 manufacturing business objectives), `instructions` (natural-language monitoring rules referencing the 5 anomaly types and threshold values from config), `dataSources` (one `KustoDatabase` entry with `databaseId`), `actions` (one `PowerAutomateAction` with parameters schema: EquipmentId, AnomalyType, Value, Threshold, Severity per `contracts/operations-agent-def.md`), `shouldRun` (from config), `recipient` (from config `recipientUserId`, omit if null)
  4. Base64-encodes the JSON and calls Fabric REST API `POST /items` (create) or `POST /items/{id}/updateDefinition` (update) — idempotent via list+filter by displayName
  5. Saves `operationsAgent.id` back to `config.json`
  6. Uses `DefaultAzureCredential` for auth per constitution
- [x] T007 [US1] Create `deploy/Deploy-OperationsAgent.ps1` — PowerShell orchestration wrapper that calls `deploy/deploy_foundry_agent.py` then `deploy/deploy_operations_agent.py` in order, accepts `-OntologyPath` parameter, follows existing `deploy/Deploy-DataAgent.ps1` pattern
- [x] T008 [US1] Create `tests/test_operations_agent.py` — verification script that:
  1. Reads `config.json` for workspace ID and Operations Agent ID
  2. Calls `GET /workspaces/{wsId}/items/{itemId}` to verify item exists and type is `OperationsAgent`
  3. Calls `getDefinition` to retrieve and decode `Configurations.json`, verifies goals, dataSources, actions structure
  4. Prints pass/fail summary

**Checkpoint**: Operations Agent deployed and verified in workspace. Can be tested independently by checking Fabric portal.

---

## Phase 4: User Story 2 — Configure Power Automate Custom Action (Priority: P1)

**Goal**: Document the manual Power Automate flow setup that bridges the Operations Agent to the Foundry Agent.

**Independent Test**: Follow quickstart steps, trigger the flow manually with sample parameters, verify HTTP call succeeds.

### Implementation for User Story 2

- [x] T009 [US2] Ensure `specs/002-operations-agent/quickstart.md` Step 6 (Configure Power Automate Flow) is complete with: (a) how to get the Operations Agent connection string from Fabric portal, (b) how to create the flow with Fabric Activator trigger, (c) how to add the HTTP POST action to Foundry REST API with exact body template including Power Automate expressions for dynamic parameters per `contracts/alert-payload.md`, (d) optional follow-up actions (Teams post, incident log), (e) how to save the connection string back to `config.json`
- [x] T010 [US2] Add a test payload JSON file at `tests/sample_alert_payload.json` containing a sample alert (EquipmentId=SG-EQ-003, AnomalyType=temperature_exceedance, Value=1180, Threshold=1100, Severity=critical) that can be pasted into Power Automate's test runner for manual validation

**Checkpoint**: Power Automate flow documented and testable with sample payload. Manual setup follows quickstart.

---

## Phase 5: User Story 3 — Deploy Foundry Agent with Multi-System Capabilities (Priority: P1)

**Goal**: Deploy a Microsoft Foundry prompt agent with `fabric_dataagent_preview` tool (existing Data Agent) and `file_search` tool (KB articles vector store).

**Independent Test**: Run `deploy/deploy_foundry_agent.py`, then invoke the agent directly via HTTP with a sample alert and verify it returns a structured response with ontology context and KB references.

### Implementation for User Story 3

- [x] T011 [US3] Create `deploy/deploy_foundry_agent.py` — main deploy script that:
  1. Reads `config.json` for `foundryAgent` section (projectEndpoint, model, fabricConnectionId, agentName) and validates
  2. Authenticates via `DefaultAzureCredential` and creates `AgentsClient` from `azure-ai-projects`
  3. Creates a vector store via the SDK
  4. Uploads all 8 KB `.md` files from `ontologies/SaintGobain/foundry-agent/knowledge/` to the vector store
  5. Waits/polls for vector store file processing to complete (all files status `completed`)
  6. Reads system prompt from `ontologies/SaintGobain/foundry-agent/system-prompt.md`
  7. Creates (or updates) the prompt agent with: name=`agentName`, model=`model`, instructions=system prompt, tools=[`fabric_dataagent_preview` with `fabricConnectionId`, `file_search`], tool_resources=[vector store for file_search]
  8. Saves `foundryAgent.agentId` and `foundryAgent.vectorStoreId` to `config.json`
  9. Idempotent: lists existing agents by name, updates if found, creates if not
- [x] T012 [US3] Create `tests/test_foundry_agent.py` — verification + invocation test that:
  1. Reads `config.json` for Foundry endpoint and agent name
  2. Sends a `POST /openai/v1/responses` with a sample temperature_exceedance alert for SG-EQ-003 per `contracts/foundry-agent-api.md`
  3. Verifies response has `status: completed` and `output` contains text
  4. Prints the agent's structured response (Context Analysis, Root Cause, Actions, KB References)
  5. Checks that the response mentions SG-EQ-003, equipment hierarchy, and at least one KB article reference

**Checkpoint**: Foundry Agent deployed and verified via direct invocation. Works independently of Operations Agent and Power Automate.

---

## Phase 6: User Story 4 — End-to-End Pipeline Validation (Priority: P1)

**Goal**: Validate the full chain: anomalous telemetry → Operations Agent → Power Automate → Foundry Agent → structured response.

**Independent Test**: Ingest a high-temperature telemetry row, wait for the Operations Agent evaluation cycle, verify Power Automate run history, verify Foundry Agent response.

### Implementation for User Story 4

- [x] T013 [US4] Create `tests/test_e2e_pipeline.py` — end-to-end validation script that:
  1. Reads `config.json` for workspace, KQL database, and Foundry details
  2. Ingests a SensorTelemetry row with Temperature=1200°C for SG-SN-001 via KQL `.ingest inline` (reuse pattern from `deploy/ingest_sample_telemetry.py`)
  3. Prints instructions: "Check Teams for notification from Operations Agent (1–5 min evaluation cycle)"
  4. Prints instructions: "Check Power Automate run history at make.powerautomate.com"
  5. Optionally invokes the Foundry Agent directly with the same alert parameters as a shortcut to verify Foundry Agent readiness
  6. Prints expected end-to-end latency note (<5 min)
- [x] T014 [US4] Update `deploy/Deploy-OperationsAgent.ps1` to optionally run `tests/test_operations_agent.py` and `tests/test_foundry_agent.py` after deployment when `-Validate` switch is passed

**Checkpoint**: Full pipeline validated. Demo-ready.

---

## Phase 7: User Story 5 — Configure Alert Thresholds & Agent Goals (Priority: P2)

**Goal**: Make Operations Agent thresholds configurable via `config.json` without code changes.

**Independent Test**: Change a threshold in config.json, re-deploy, verify the `Configurations.json` reflects the new value.

### Implementation for User Story 5

- [x] T015 [US5] Enhance the `Configurations.json` generation logic in `deploy/deploy_operations_agent.py` (from T006) to template all threshold values from `config.json → operationsAgent.thresholds` into the `instructions` string — temperature_max, downtime_max_minutes, oee_min, yield_min, fault_statuses list
- [x] T016 [US5] Add fallback defaults in `deploy/deploy_operations_agent.py` when `thresholds` section is missing from config: `temperature_max=1100, downtime_max_minutes=150, oee_min=0.75, yield_min=0.85, fault_statuses=["Fault","Maintenance"]`
- [x] T017 [US5] Add a threshold validation test to `tests/test_operations_agent.py` that decodes the deployed `Configurations.json` and asserts the `instructions` text contains the configured threshold values

**Checkpoint**: Thresholds can be customized via config and verified after deployment.

---

## Phase 8: User Story 6 — Foundry Agent Multi-System Actions (Priority: P3)

**Goal**: Extend the Foundry Agent to generate structured incident reports that can be logged to the Lakehouse `FACT_INCIDENTS` Delta table.

**Independent Test**: Invoke the Foundry Agent and verify the response includes structured fields suitable for writing to the FACT_INCIDENTS schema.

### Implementation for User Story 6

- [x] T018 [US6] Create `FACT_INCIDENTS` Delta table definition in `ontologies/SaintGobain/kql/create-incidents-table.sql` with columns per `data-model.md → IncidentReport` entity: IncidentId, Timestamp, AnomalyType, Severity, EquipmentId, PlantId, LineId, TriggeringValue, Threshold, AgentAnalysis, RecommendedActions, IncidentSummary, KBReferences, ResolutionStatus, CreatedAt
- [x] T019 [US6] Update the Foundry Agent system prompt in `ontologies/SaintGobain/foundry-agent/system-prompt.md` to include an additional output section: `## Incident Record` with JSON fields matching the `FACT_INCIDENTS` schema, so Power Automate can parse and write the incident
- [x] T020 [US6] Document in `specs/002-operations-agent/quickstart.md` (add Step 6d detail) how to configure the optional Power Automate action to parse the Foundry Agent response and write an incident row to the Lakehouse via the Fabric REST API or Lakehouse SQL endpoint

**Checkpoint**: Foundry Agent outputs are compatible with FACT_INCIDENTS. Power Automate can optionally persist incidents.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T021 [P] Add inline comments and a module docstring to `deploy/deploy_operations_agent.py` and `deploy/deploy_foundry_agent.py` explaining the three-tier architecture
- [x] T022 [P] Run `specs/002-operations-agent/quickstart.md` end-to-end on a clean environment and fix any gaps in the step-by-step instructions
- [x] T023 Update `README.md` with a section on the Operations Agent feature: architecture diagram reference, deployment command (`Deploy-OperationsAgent.ps1`), and pointer to `specs/002-operations-agent/quickstart.md`

---

## Phase 10: Demo Enhancements & Hardening (2026-04-10)

**Purpose**: Improvements identified during E2E validation and demo testing

### System Prompt Enhancements

- [x] T024 [US3] Add Equipment Downtime Cost Reference table (€/hr by equipment type) to `ontologies/SaintGobain/foundry-agent/system-prompt.md` — enables financial impact estimation in agent responses
- [x] T025 [US3] Add cascading failure detection steps (5-step process) to Foundry Agent system prompt — agent now checks for cross-equipment correlation when analyzing anomalies
- [x] T026 [US3] Add Financial Impact section to structured response format in system prompt — agent reports estimated downtime cost alongside technical analysis

### Knowledge Base

- [x] T027 [US3] Update `ontologies/SaintGobain/foundry-agent/knowledge/KB-002-equipment-fault-cascade.md` with Cascading Failure Detection Checklist (4 steps, cross-equipment correlation matrix)

### Documentation & Testing

- [x] T028 Update `specs/002-operations-agent/spec.md` with Implementation Learnings section — documents destructive API redeploy, parameter mapping, and testing best practices
- [x] T029 Update `specs/002-operations-agent/plan.md` with Critical Implementation Learnings section
- [x] T030 Update `README.md` with comprehensive E2E deployment guide including all manual portal steps, anomaly injection commands, and Copilot Chat prompts for agent-assisted deployment

### Pending (Future)

- [ ] T031 Create `tests/inject_anomalies_full.py` — enhanced anomaly injection script covering all 4 rule types with ontology-valid IDs (SG-SN-001 bath temp, SG-SN-005 lehr temp, SG-SN-014 autoclave pressure, SG-EQ-004 fault, SG-LN-001 OEE, SG-EQ-008 maintenance)
- [ ] T032 Create FACT_INCIDENTS KQL table in Eventhouse (schema exists in `create-incidents-table.sql`, not yet created due to network issues during initial implementation)
- [ ] T033 Add Power Automate incident logging step — parse Foundry Agent response and write to FACT_INCIDENTS via Lakehouse SQL endpoint
- [ ] T034 Deploy RTI Dashboard with 4 KQL query panels (sensor timechart, alert timeline, incident status, equipment health)
- [ ] T035 Create demo walkthrough script with narrated steps for live presentation

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup (T001 for config structure) — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2; produces the Fabric Operations Agent
- **US2 (Phase 4)**: Depends on Phase 3 (needs Operations Agent connection string); documentation-only
- **US3 (Phase 5)**: Depends on Phase 2 only (config + validation); can run in PARALLEL with US1
- **US4 (Phase 6)**: Depends on US1 + US2 + US3 (all three components must be deployed)
- **US5 (Phase 7)**: Depends on US1 (enhances the Operations Agent deploy script)
- **US6 (Phase 8)**: Depends on US3 (extends Foundry Agent prompt and adds FACT_INCIDENTS)
- **Polish (Phase 9)**: Depends on US1–US4 being complete

### User Story Dependencies

```
Phase 1 (Setup)
  └─► Phase 2 (Foundational)
       ├─► US1 (Ops Agent)  ◄── can start immediately after Phase 2
       │    └─► US2 (Power Automate docs)
       │    └─► US5 (Configurable thresholds)
       ├─► US3 (Foundry Agent) ◄── can start in PARALLEL with US1
       │    └─► US6 (Multi-system actions)
       └─► US4 (E2E validation) ◄── requires US1 + US2 + US3
            └─► Phase 9 (Polish)
```

### Parallel Opportunities

After Phase 2 completes:
- **US1** (deploy_operations_agent.py) and **US3** (deploy_foundry_agent.py) can be implemented in parallel — they are independent scripts targeting different services
- **T002** and **T003** in Phase 1 are parallelizable
- **T004** and **T005** in Phase 2 are parallelizable
- **T021**, **T022**, **T023** in Phase 9 are parallelizable

---

## Implementation Strategy

### MVP First (US1 + US3 → US4)

1. Complete Phase 1: Setup (config + system prompt + KB check)
2. Complete Phase 2: Foundational (helpers + validation)
3. Complete US1: Deploy Operations Agent → verify in Fabric portal
4. Complete US3: Deploy Foundry Agent → invoke directly via REST
5. Complete US2: Wire Power Automate (manual, documented)
6. Complete US4: End-to-end validation
7. **STOP and DEMO**: Full pipeline working

### Incremental Delivery

1. Setup + Foundational → infrastructure ready
2. US1 (Ops Agent) → detects anomalies, sends Teams notifications
3. US3 (Foundry Agent) → intelligent analysis via direct invocation
4. US2 (Power Automate) → bridges the two agents
5. US4 (E2E) → full demo-ready pipeline
6. US5 (Thresholds) → configurable for other plants/domains
7. US6 (Incidents) → audit trail and downstream actions

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Power Automate (US2) is documentation-only — manual setup in portal
- No Azure Function, no custom tool handlers — architecture is Fabric RTI + Power Automate + Foundry native tools
- All deploy scripts use `DefaultAzureCredential` per constitution
- All deploy scripts are idempotent (create-or-update)
- KB articles already exist in repo — T003 is a verification step, not creation
- Commit after each task or logical group
