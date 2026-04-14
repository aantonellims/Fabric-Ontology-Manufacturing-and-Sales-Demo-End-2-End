# Implementation Plan: Fabric Operations Agent → Power Automate → Microsoft Foundry Agent

**Branch**: `002-operations-agent` | **Date**: 2026-04-08 | **Updated**: 2026-04-10 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-operations-agent/spec.md`
**Status**: **Implemented & Demo-Validated** (2026-04-10)

## Summary

Deploy a three-tier agentic pipeline on top of the existing 001-ontology-e2e deployment: (1) a **Fabric Operations Agent** (native RTI item) that monitors KQL telemetry and triggers actions, (2) a **Power Automate flow** that bridges the Operations Agent to the Foundry Agent via a single synchronous REST call, and (3) a **Microsoft Foundry Agent** (prompt agent) with two native tools — `fabric_dataagent_preview` (connecting to the existing Fabric Data Agent from 001) and `file_search` (a knowledge index with 8 KB articles). No Azure Function wrapper, no custom tool handlers, no invoke loop.

> **Validated**: Full E2E pipeline tested 2026-04-10. Operations Agent (4 playbook rules) → Power Automate → Foundry Agent (with Data Agent + KB search) → structured analysis response. Foundry Agent successfully resolves ontology hierarchy via Data Agent tool (e.g., SG-SN-003 → Float Bath → Float Line 1 → Aachen plant).

## Technical Context

**Language/Version**: Python 3.11+ (primary), PowerShell 7+ (orchestration)
**Primary Dependencies**: `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`)
**Storage**: Fabric Eventhouse/KQL (read — monitored by Operations Agent), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table, P3)
**Testing**: Manual validation scripts (Python), end-to-end pipeline test
**Target Platform**: Microsoft Fabric (Operations Agent, Data Agent) + Azure AI Foundry (Foundry Agent) + Power Automate (bridge)
**Project Type**: Deployment scripts + configuration artifacts
**Performance Goals**: End-to-end < 5 minutes (dominated by Operations Agent evaluation cycle); Foundry Agent response < 30s
**Constraints**: Operations Agent preview must be tenant-enabled; Power Automate requires manual setup; Foundry-Fabric connection requires manual setup in portal
**Scale/Scope**: 1 Operations Agent, 1 Power Automate flow, 1 Foundry Agent, 8 KB articles

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Ontology-Driven Architecture | ✅ PASS | Foundry Agent queries ontology via the existing Fabric Data Agent (ontology-only source). No direct Lakehouse/KQL queries from Foundry Agent. |
| II. Fabric-Native, Script-First Deployment | ✅ PASS | Operations Agent via Fabric REST API. Foundry Agent via `azure-ai-projects` SDK. Power Automate is manual (documented in quickstart). |
| III. Separation of Master Data and Telemetry | ✅ PASS | No changes to existing data architecture. Operations Agent reads KQL; Data Agent handles both via ontology bindings. |
| IV. Validate Before Deploy | ✅ PASS | Scripts query existing items before create/update. Config validated before use. |
| V. Saint-Gobain Manufacturing Domain | ✅ PASS | KB articles, system prompt, and monitoring rules are SG-specific. |
| VI. Ontology-Centric Data Agent | ✅ PASS | The existing Data Agent (SG_ManufacturingAgent) is used as-is — Foundry Agent delegates all data queries to it. |
| Config in `config.json` | ✅ PASS | All resource IDs stored in `config.json`. No hardcoded IDs. |
| `DefaultAzureCredential` | ✅ PASS | All scripts use `DefaultAzureCredential` or `az account get-access-token`. |
| Idempotent scripts | ✅ PASS | Create-or-update semantics for all deploy scripts. |

**Gate result: PASS — no violations.**

## Project Structure

### Documentation (this feature)

```text
specs/002-operations-agent/
├── plan.md              # This file
├── research.md          # Phase 0 — technology decisions & rationale
├── data-model.md        # Phase 1 — entity definitions & data flow
├── quickstart.md        # Phase 1 — step-by-step deployment guide
├── contracts/           # Phase 1 — interface contracts
│   ├── alert-payload.md         # Alert schema (Ops Agent → Power Automate → Foundry)
│   ├── foundry-agent-api.md     # Foundry Agent identity, tools, REST invocation, response
│   ├── operations-agent-def.md  # Operations Agent Configurations.json schema
│   └── config-extensions.md     # config.json new sections (operationsAgent, foundryAgent)
└── tasks.md             # Phase 2 output (NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
deploy/
├── deploy_operations_agent.py   # NEW — creates/updates Fabric Operations Agent item
├── deploy_foundry_agent.py      # NEW — creates Foundry prompt agent + knowledge index
└── Deploy-OperationsAgent.ps1   # NEW — orchestrates both deploy scripts

ontologies/SaintGobain/
├── config.json                  # EXTENDED — operationsAgent + foundryAgent sections
├── data-agent-definition.json   # EXISTING (from 001) — referenced by Foundry Agent
└── foundry-agent/
    ├── system-prompt.md         # NEW — Foundry Agent system prompt
    └── knowledge/               # EXISTING — 8 KB articles (KB-001..KB-008)

tests/
├── test_operations_agent.py     # NEW — verify Operations Agent exists in workspace
├── test_foundry_agent.py        # NEW — invoke Foundry Agent directly via REST
└── test_e2e_pipeline.py         # NEW — inject anomaly → verify full chain
```

**Structure Decision**: Flat deployment scripts in `deploy/` (existing pattern), knowledge artifacts under `ontologies/SaintGobain/foundry-agent/` (existing), test scripts in `tests/`. No `agent_wrapper/` folder — eliminated by architecture simplification.

**What was removed vs. the previous plan**:
- ~~`agent_wrapper/`~~ folder and all Azure Function code
- ~~`deploy/deploy_agent_wrapper.py`~~
- ~~Custom tool handlers~~ (`query_ontology`, `query_telemetry`, `get_equipment_context`)
- ~~`agentWrapper`~~ section in `config.json`

## Complexity Tracking

No constitution violations — no entries needed.

---

## Phase 0: Research Summary

See [research.md](research.md) for full decision records.

| # | Decision | Chosen | Key Rationale |
|---|----------|--------|---------------|
| 1 | Fabric Operations Agent | Native RTI item via REST API | Purpose-built for KQL monitoring; generates its own playbook; Teams notifications built-in |
| 2 | Power Automate Bridge | Fabric Activator trigger → HTTP POST to Foundry REST API | Native Ops Agent integration; built-in retry/logging; single synchronous HTTP call |
| 3 | Foundry Agent Invocation | `POST /openai/v1/responses` (synchronous) | Single HTTP call; no invoke loop, no wrapper, no thread/run management needed |
| 4 | Foundry Agent Tools | `fabric_dataagent_preview` + `file_search` (native) | Data Agent provides ontology/KQL/semantic model; file_search provides KB articles; no custom handlers |
| 5 | Knowledge Index | Vector store with 8 KB articles via `file_search` | Equipment-specific resolution procedures; uploaded at deploy time via SDK |

## Phase 1: Design Summary

See [data-model.md](data-model.md) for entity definitions, [contracts/](contracts/) for interface schemas, [quickstart.md](quickstart.md) for deployment steps.

### Entities

| Entity | Type | Location |
|--------|------|----------|
| OperationsAgentDefinition | Fabric Item (`Configurations.json`) | Fabric workspace |
| AlertPayload | Runtime data | Ops Agent → Power Automate → Foundry REST API |
| FoundryAgent | Azure AI Foundry prompt agent | Foundry project |
| IncidentReport | Delta table row (`FACT_INCIDENTS`) | Fabric Lakehouse (P3) |
| OperationsAgentConfig | Configuration | `config.json` → `operationsAgent` |
| FoundryAgentConfig | Configuration | `config.json` → `foundryAgent` |

### Deployment Scripts

| Script | Creates | API |
|--------|---------|-----|
| `deploy/deploy_operations_agent.py` | Fabric Operations Agent item | Fabric REST API (`/items`, `updateDefinition`) |
| `deploy/deploy_foundry_agent.py` | Foundry prompt agent + vector store + file uploads | `azure-ai-projects` SDK (`AgentsClient`) |
| `deploy/Deploy-OperationsAgent.ps1` | Orchestrates both deploy scripts | PowerShell wrapper |

### Manual Steps (documented in quickstart)

| Step | What | Why Manual |
|------|------|------------|
| Publish Fabric Data Agent | Set Data Agent to "Published" state in Fabric portal | Fabric REST API doesn't support publish action programmatically |
| Create Foundry-Fabric connection | Add Microsoft Fabric connection in Foundry → Connected Resources | Requires interactive consent for cross-service auth |
| Wire Power Automate flow | Fabric Activator trigger → HTTP POST to Foundry REST API | Power Automate connections require interactive auth consent |

### Data Flow (End-to-End)

```
KQL Telemetry ──► Fabric Ops Agent ──► Power Automate ──► Foundry REST API
                  (detects anomaly)    (passes params)    POST /openai/v1/responses
                                                          │
                                                          ▼
                                                    Foundry Agent
                                                    (prompt agent)
                                                    │
                                                    ├─► fabric_dataagent_preview
                                                    │   (existing Fabric Data Agent:
                                                    │    ontology GQL, KQL, semantic model)
                                                    │
                                                    ├─► file_search
                                                    │   (KB-001..KB-008 knowledge index)
                                                    │
                                                    └─► Structured response
                                                        (context + root cause + actions)
                                                        │
                                                        ▼
                                                    Power Automate
                                                    (optional: Teams post, incident log)
```

## Critical Implementation Learnings (2026-04-10)

### ⚠️ DO NOT re-deploy Operations Agent via API after portal setup

The Fabric REST API `updateDefinition` call **wipes the playbook, action connection, recipient, and shouldRun state**. The playbook (auto-generated rules) and action connections are internal state managed by the portal — they cannot be set via the API definition.

**Impact**: After an API re-deploy, you must manually:
1. Paste instructions in the portal
2. Click "Generate Playbook"
3. Reconnect the Power Automate flow
4. Set the recipient
5. Start the agent

**Recommendation**: Use `deploy/deploy_operations_agent.py` only for **initial creation**. All subsequent updates should be done in the Fabric portal.

### Power Automate Parameter Mapping

- Parameters in `triggerBody()?['inputFields']` — not top-level
- Operations Agent instructions must explicitly state column-to-parameter mapping (e.g., "EquipmentId set to the SensorId column value")
- Without explicit mapping, the playbook sends empty parameter values

### Foundry Agent Capabilities (Validated)

- `fabric_dataagent_preview` resolves full ontology hierarchy: Sensor → Equipment → Line → Plant
- Example trace: SG-SN-003 → Tin Level → Float Bath (SG-EQ-001) → Float Line 1 → Aachen Flat Glass
- Sibling sensor resolution may hit query complexity limits (partial results)
- System prompt includes Equipment Downtime Cost Reference (€/hr) and cascading failure detection
- 8 KB articles in vector store, all indexed and searchable

### Testing Best Practices

- Always use ontology-valid IDs: SG-SN-001 to SG-SN-020, SG-EQ-001 to SG-EQ-018
- Use `tests/inject_anomalies.py` for reproducible anomaly injection
- Use `tests/quick_check.py` to verify agent state before/after changes
- Operations Agent evaluation cycle: 1-5 minutes from data ingestion to action trigger
