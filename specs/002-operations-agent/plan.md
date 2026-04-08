# Implementation Plan: Fabric Operations Agent → Power Automate → Azure Function Wrapper → Microsoft Foundry Agent

**Branch**: `002-operations-agent` | **Date**: 2026-04-08 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-operations-agent/spec.md`

## Summary

Deploy a four-tier agentic pipeline for manufacturing incident response: a **Fabric Operations Agent** (native RTI item) monitors KQL telemetry for anomalies and triggers a **Power Automate flow**, which calls an **Azure Function Wrapper** via HTTP. The wrapper handles the Foundry Agent's stateful conversation loop (create thread → add message → create run → poll → execute tool handlers → submit results) and returns a structured response synchronously. The **Microsoft Foundry Agent** (prompt agent in Azure AI Foundry) is the intelligent core that queries the manufacturing ontology and telemetry to produce root-cause analysis, corrective actions, and incident reports.

## Technical Context

**Language/Version**: Python 3.11+ (primary), PowerShell 7+ (orchestration)
**Primary Dependencies**: `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), `azure-functions` (Azure Functions runtime v4 Python), Fabric REST API (`/workspaces/`, `/items/`, `updateDefinition`, KQL Management API), Ontology GQL API
**Storage**: Fabric Eventhouse/KQL (read — anomaly source, telemetry queries), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table)
**Testing**: Python scripts (`tests/test_operations_agent.py`, `tests/test_foundry_agent.py`, `tests/test_agent_wrapper.py`, `tests/test_e2e_pipeline.py`)
**Target Platform**: Microsoft Fabric + Azure Functions + Azure AI Foundry + Power Automate
**Project Type**: Multi-service deployment (Fabric item + Azure Function + AI agent + manual flow)
**Performance Goals**: End-to-end pipeline < 5 minutes (dominated by Operations Agent eval cycle); Azure Function wrapper response < 60s
**Constraints**: Power Automate flow requires manual one-time setup (cannot be scripted); Azure Function needs a Function App resource in Azure
**Scale/Scope**: 5 plants, 18 equipment, 20 sensors, 5 anomaly types — single-tenant demo deployment

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | Status | Notes |
|------|--------|-------|
| I. Ontology-Driven Architecture | ✅ PASS | Foundry Agent queries ontology via GQL through the wrapper's tool handlers. Equipment hierarchy is ontology-first. |
| II. Fabric-Native, Script-First Deployment | ✅ PASS | Operations Agent via REST API. Azure Function via `az functionapp` CLI. Foundry Agent via `azure-ai-projects` SDK. All scripted. Power Automate is the sole manual exception (documented). |
| III. Separation of Master Data and Telemetry | ✅ PASS | Reads KQL (telemetry) and GQL (master data) via separate tool handlers. Writes to Lakehouse `FACT_INCIDENTS`. No mixing. |
| IV. Validate Before Deploy | ✅ PASS | Scripts validate config thresholds, check for existing resources, verify KQL database ID and Foundry endpoint before deployment. |
| V. Saint-Gobain Manufacturing Domain | ✅ PASS | All goals, instructions, system prompts reference SG manufacturing context. |
| VI. Ontology-Centric Data Agent | ⚠️ N/A | This adds a separate Operations Agent — existing Data Agent (001) unchanged. Foundry Agent accesses ontology via GQL API calls, not Fabric's native ontology binding. |

**Justification for VI**: The Foundry Agent operates outside Fabric's ontology runtime — it accesses ontology data via GQL API calls through the wrapper's tool handlers. Architecturally different from the Data Agent but ontology-centric in practice.

## Project Structure

### Documentation (this feature)

```text
specs/002-operations-agent/
├── plan.md              # This file
├── research.md          # Phase 0 — technology decisions
├── data-model.md        # Phase 1 — entity schemas & data flow
├── quickstart.md        # Phase 1 — step-by-step deployment guide
├── contracts/
│   ├── alert-payload.md           # AlertPayload schema (chain passthrough)
│   ├── azure-function-wrapper.md  # Azure Function HTTP contract & tool handlers
│   ├── config-extensions.md       # config.json new sections
│   ├── foundry-agent-api.md       # Foundry Agent tools & response format
│   └── operations-agent-def.md    # Configurations.json schema & REST API
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
deploy/
├── deploy_operations_agent.py    # Fabric Operations Agent item via REST API
├── deploy_foundry_agent.py       # Foundry prompt agent via azure-ai-projects SDK
├── deploy_agent_wrapper.py       # Azure Function deployment via az functionapp CLI
├── Deploy-OperationsAgent.ps1    # PowerShell orchestrator (all 3 deploy scripts)
└── ...                           # Existing 001 scripts (unchanged)

agent_wrapper/                    # Azure Function project (self-contained)
├── function_app.py               # HTTP trigger: invoke loop + dispatch to tool_handlers
├── tool_handlers.py              # query_ontology, query_telemetry, get_equipment_context
├── host.json                     # Azure Functions host config
├── local.settings.json           # Local dev settings (gitignored)
└── requirements.txt              # azure-ai-projects, azure-identity, requests

ontologies/SaintGobain/
├── config.json                   # Extended: +operationsAgent, +foundryAgent, +agentWrapper
├── operations-agent/
│   └── Configurations.json       # Generated at deploy time from config thresholds
└── foundry-agent/
    ├── system-prompt.md          # Foundry Agent system prompt (manufacturing context)
    └── tools.json                # Function-calling tool definitions (3 tools)

tests/
├── test_operations_agent.py      # Verify Operations Agent item in Fabric
├── test_foundry_agent.py         # Direct Foundry Agent invocation test
├── test_agent_wrapper.py         # Azure Function wrapper HTTP integration test
└── test_e2e_pipeline.py          # Full chain validation
```

**Structure Decision**: Follows existing pattern — Python deploy scripts, PowerShell wrappers, config in `ontologies/SaintGobain/`. New `agent_wrapper/` at repo root for the Azure Function project (self-contained, independently deployable). Foundry Agent artifacts co-located in `ontologies/SaintGobain/foundry-agent/`.

## Four-Tier Architecture

```
┌──────────────┐   ┌───────────────┐   ┌──────────────────┐   ┌────────────┐
│ Fabric Ops   │   │ Power Automate│   │ Azure Function   │   │ Foundry    │
│ Agent (RTI)  │──►│ Flow (custom  │──►│ Wrapper          │──►│ Agent      │
│              │   │ action)       │   │                  │   │            │
│• monitors KQL│   │• receives     │   │• HTTP trigger    │   │• prompt    │
│• detects     │   │  alert params │   │• create thread   │   │  agent     │
│• Teams notify│   │• HTTP POST    │   │• add message     │   │• gpt-4o   │
│• triggers PA │   │  to wrapper   │   │• create run      │   │• function  │
│              │   │               │   │• poll status     │   │  calling   │
│ Fabric item  │   │ Manual setup  │   │• execute tools:  │   │            │
│ REST API     │   │ (one-time)    │   │  query_ontology  │   │ Foundry    │
│              │   │               │   │  query_telemetry │   │ SDK deploy │
│              │   │               │   │  get_equip_ctx   │   │            │
│              │   │               │   │• submit results  │   │            │
│              │   │               │   │• return response │   │            │
└──────────────┘   └───────────────┘   └──────────────────┘   └────────────┘
       │ reads                                  │ calls
       ▼                                        ▼
  ┌────────────────────────────────────────────────────────────────────┐
  │                    Existing 001-ontology-e2e                       │
  │   Eventhouse (KQL)  │  Ontology (GQL)  │  Lakehouse  │  Sem Model │
  └────────────────────────────────────────────────────────────────────┘
```

**Why the Azure Function Wrapper exists**: Power Automate's HTTP action is synchronous (fire → wait → receive response), but the Foundry Agent API is asynchronous and stateful (create thread → add message → create run → poll for `requires_action` → execute tool calls → submit results → poll until done). The wrapper bridges these two models. It also hosts the 3 tool handler implementations (GQL calls, KQL calls) that execute when the Foundry Agent requests function calls during its reasoning loop.

## Deployment Scripts

| Script | Technology | Creates | Idempotent |
|--------|-----------|---------|------------|
| `deploy/deploy_operations_agent.py` | Fabric REST API | Operations Agent Fabric item | ✅ create-or-update |
| `deploy/deploy_foundry_agent.py` | `azure-ai-projects` SDK | Foundry prompt agent | ✅ update-in-place |
| `deploy/deploy_agent_wrapper.py` | `az functionapp` CLI | Azure Function App + code deploy | ✅ redeploy overwrites |
| `deploy/Deploy-OperationsAgent.ps1` | PowerShell | Orchestrates all 3 Python scripts | ✅ |
| *(manual)* Power Automate flow | Portal UI | Flow with Fabric Activator trigger | N/A |

## Deployment Order

1. **Foundry Agent** — create the prompt agent first (needed for wrapper config)
2. **Azure Function Wrapper** — deploy with Foundry Agent endpoint configured
3. **Operations Agent** — create the Fabric item with Power Automate action
4. **Power Automate flow** — manual one-time setup linking Operations Agent → wrapper URL

## Complexity Tracking

No constitution violations requiring justification. The Azure Function is the only non-Fabric component, justified by the need to bridge Power Automate's sync HTTP to Foundry's async conversation API and host tool handler implementations.
