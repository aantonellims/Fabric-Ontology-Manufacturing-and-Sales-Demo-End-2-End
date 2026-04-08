# Implementation Plan: Fabric Operations Agent with Microsoft Foundry Integration

**Branch**: `002-operations-agent` | **Date**: 2026-04-08 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/002-operations-agent/spec.md`
**Status**: Phase 1 complete — ready for `/speckit.tasks`

## Summary

Deploy an Operations Agent layer on top of the existing 001-ontology-e2e deployment that monitors KQL telemetry tables for anomalous conditions (temperature exceedances, downtime, OEE drops, equipment faults, yield degradation) and triggers a Microsoft Foundry Agent for intelligent incident response. The Foundry Agent queries the existing ontology for equipment context (hierarchy, siblings, sensors), generates corrective action recommendations, and produces structured incident reports. Anomaly detection uses KQL-based queries executed via a Fabric Data Pipeline on a configurable schedule. The Foundry Agent is deployed as a prompt agent with function-calling tools via the `azure-ai-projects` SDK. Integration between detection and response uses a Python trigger script that acts as the function-calling middleware.

### Critical Design Decisions

1. **KQL-Based Anomaly Detection (not Activator GUI)**: Fabric Activator (Reflex) has limited REST API support for programmatic rule deployment. Instead, anomaly detection uses KQL queries executed by a Python monitor script, scheduled via a Fabric Data Pipeline Notebook activity. This aligns with the constitution's "script-first" principle and is fully deployable via REST API. See [research.md](research.md) Decision 1.

2. **Foundry Prompt Agent with Function-Calling Tools**: The Foundry Agent is a prompt agent (not a hosted container) that uses function-calling to interact with the ontology and KQL. The trigger script acts as the function-calling middleware — executing tool calls against Fabric APIs and feeding results back. This avoids Docker/ACR infrastructure while providing full tool capabilities. See [research.md](research.md) Decision 2.

3. **Python Trigger Script as Integration Middleware**: Rather than HTTP webhooks (which require additional endpoint hosting), the trigger script is a Python module that: (a) runs KQL anomaly queries, (b) invokes the Foundry Agent via SDK, (c) handles function-call execution loop, (d) persists incident reports. This is orchestrated by a Fabric Data Pipeline on a 5-minute schedule. See [research.md](research.md) Decision 3.

4. **KQL Schema Mapping**: The spec references field names (e.g., `DownTimeMinutes`, `OperatingStatus`) that differ from the actual KQL table schema (`RunHours`, `Status`). Anomaly rules use the actual KQL column names. Yield is calculated as `1 - DefectRate` from `ProductionMetrics`. See [research.md](research.md) Decision 4.

5. **Incident Reports in Lakehouse Delta Table**: Agent responses are persisted as rows in a new `FACT_INCIDENTS` Delta table in the existing Lakehouse. This integrates with the existing star schema and enables Power BI reporting on incidents. See [research.md](research.md) Decision 5.

## Technical Context

**Language/Version**: Python 3.11+ (primary), PowerShell 7+ (orchestration)
**Primary Dependencies**: `azure-ai-projects` (Foundry Agent SDK), `azure-identity` (DefaultAzureCredential), Fabric REST API (`/workspaces/`, `/items/`, KQL Management API), Ontology GQL API
**Storage**: Fabric Eventhouse/KQL (read — anomaly source), Fabric Lakehouse (write — `FACT_INCIDENTS` Delta table)
**Testing**: Python pytest — unit tests for anomaly query logic, integration tests for agent invocation, E2E tests with injected anomalous telemetry
**Target Platform**: Microsoft Fabric (capacity: `msfabric001`) + Azure AI Foundry (same region)
**Project Type**: Infrastructure-as-code / deployment automation (additive to 001-ontology-e2e)
**Performance Goals**: End-to-end pipeline (detection → agent response) < 2 minutes (SC-003); anomaly evaluation every 5 minutes
**Constraints**: No modification to existing 001 resources (FR-017); all scripts idempotent (FR-018); no stored credentials; resource IDs in `config.json`
**Scale/Scope**: 5 anomaly types, 18 equipment items, 20 sensors, 12 production lines across 5 plants; ~1 Foundry Agent invocation per anomaly detected per cycle

## Constitution Check

*GATE: Evaluated against `.specify/memory/constitution.md` v2.0.0*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Ontology-Driven Architecture | ✅ PASS | Foundry Agent queries ontology for equipment hierarchy context (Plant→Line→Equipment→Sensor); alert payloads include resolved plant/equipment relationships; anomaly detection reads telemetry bound to ontology entities |
| II. Fabric-Native, Script-First | ✅ PASS | All deployment via Python scripts (`deploy_foundry_agent.py`, `deploy_monitoring.py`, `deploy_trigger.py`) + PowerShell orchestration (`Deploy-OperationsAgent.ps1`); `DefaultAzureCredential` for auth; no portal clicks required |
| III. Separation Master/Telemetry | ✅ PASS | Anomaly detection reads from KQL telemetry tables (Eventhouse); incident reports written to Lakehouse Delta table; master data context from ontology |
| IV. Validate Before Deploy | ✅ PASS | Scripts check for existing Foundry Agent, Data Pipeline, Delta table before creating; validate config.json thresholds; confirm KQL tables exist before deploying rules |
| V. Saint-Gobain Domain | ✅ PASS | Anomaly types match SG manufacturing operations (glass furnace temperature, glass line OEE, equipment faults); agent system prompt includes SG plant names, equipment types, product brands |
| VI. Ontology-Centric Data Agent | ✅ PASS | Foundry Agent's primary context source is the ontology — GQL traversal for equipment hierarchy, sensor relationships; KQL used only for time-series data supporting the anomaly context |

**Gate Result**: All 6 constitution principles pass. No violations to track.

## Project Structure

### Documentation (this feature)

```text
specs/002-operations-agent/
├── plan.md              # This file
├── research.md          # Phase 0: technology decisions & rationale
├── data-model.md        # Phase 1: entity schemas & KQL column mapping
├── quickstart.md        # Phase 1: deployment guide
├── contracts/
│   ├── alert-payload.md     # Alert payload schema (Activator/KQL → trigger)
│   ├── foundry-agent-api.md # Foundry Agent input/output contract
│   └── config-extensions.md # config.json schema additions
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
deploy/
├── deploy_foundry_agent.py      # NEW: Deploy Foundry Agent via azure-ai-projects SDK
├── deploy_monitoring.py         # NEW: Deploy anomaly detection (KQL queries + scheduling)
├── deploy_trigger.py            # NEW: Deploy trigger pipeline (Data Pipeline + Notebook)
├── Deploy-OperationsAgent.ps1   # NEW: Orchestration wrapper for all 3 deploy scripts

ontologies/SaintGobain/
├── config.json                  # MODIFIED: +monitoring, +foundryAgent, +notifications sections
├── monitoring/
│   └── anomaly-rules.json       # NEW: KQL anomaly query definitions & thresholds
├── foundry-agent/
│   ├── system-prompt.md         # NEW: Foundry Agent system prompt (SG manufacturing context)
│   ├── tools.json               # NEW: Function-calling tool definitions (ontology, KQL, report)
│   └── sample-alerts.json       # NEW: Sample alert payloads for testing

tests/
├── test_monitoring.py           # NEW: Validate anomaly detection queries
├── test_foundry_agent.py        # NEW: Validate agent deployment & invocation
└── test_e2e_pipeline.py         # NEW: End-to-end pipeline test
```

**Structure Decision**: Follows the existing project convention — Python deploy scripts in `deploy/`, configuration/definitions under `ontologies/SaintGobain/`, tests in `tests/`. New subdirectories (`monitoring/`, `foundry-agent/`) are added under the ontology folder to parallel the existing structure (`ontology/`, `semantic-model/`, `kql/`, `simulator/`). No new top-level directories needed.
