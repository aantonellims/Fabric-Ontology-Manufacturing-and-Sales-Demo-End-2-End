# Data Model: Fabric Operations Agent → Power Automate → Microsoft Foundry Agent

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Entity Overview

```
┌───────────────────────┐     ┌──────────────────┐     ┌──────────────────────┐
│ OperationsAgentDef    │     │   AlertPayload   │     │   Foundry Agent      │
│ (Configurations.json) │────►│ (Power Automate  │────►│ (Prompt Agent)       │
│                       │     │  action params)  │     │                      │
│ • goals[]             │     │ • EquipmentId    │     │ Tools:               │
│ • instructions        │     │ • AnomalyType    │     │ • fabric_dataagent_  │
│ • dataSources[]       │     │ • Value          │     │   preview (→ existing│
│ • actions[]           │     │ • Threshold      │     │   Fabric Data Agent) │
│ • shouldRun           │     │ • Severity       │     │ • file_search (KB    │
│ • recipient           │     │ • Timestamp      │     │   articles vector    │
└───────────────────────┘     └──────────────────┘     │   store)             │
                                                        └──────────┬───────────┘
                                                                   │
                                                                   ▼
                              ┌──────────────────┐     ┌──────────────────────┐
                              │  IncidentReport  │◄────│ Structured Response  │
                              │ (Delta table row)│     │ (via Power Automate) │
                              │                  │     │                      │
                              │ • IncidentId     │     │ • Context analysis   │
                              │ • AgentAnalysis  │     │ • Root cause         │
                              │ • Actions        │     │ • Corrective actions │
                              │ • Summary        │     │ • Incident summary   │
                              └──────────────────┘     └──────────────────────┘

┌───────────────────────┐     ┌──────────────────┐
│ FoundryAgentConfig    │     │ OpsAgentConfig   │
│ (config.json)         │     │ (config.json)    │
│                       │     │                  │
│ • projectEndpoint     │     │ • id             │
│ • agentId             │     │ • thresholds{}   │
│ • agentName           │     │ • powerAutomate  │
│ • model               │     │   ConnectionStr  │
│ • fabricConnectionId  │     │                  │
│ • vectorStoreId       │     │                  │
└───────────────────────┘     └──────────────────┘
```

## Data Flow (End-to-End)

```
KQL Telemetry ──► Fabric Ops Agent ──► Power Automate ──► Foundry REST API
                  (detects anomaly)    (passes params)    POST /openai/v1/responses
                                                          │
                                                          ▼
                                                    Foundry Agent (server-side)
                                                    │
                                                    ├─► fabric_dataagent_preview
                                                    │   → existing Fabric Data Agent
                                                    │     → ontology GQL queries
                                                    │     → KQL telemetry queries
                                                    │     → semantic model queries
                                                    │
                                                    ├─► file_search
                                                    │   → KB-001..KB-008 vector store
                                                    │
                                                    └─► Structured response
                                                        │
                                                        ▼
                                                    Power Automate
                                                    │
                                                    ├─► (optional) Teams post
                                                    └─► (optional) FACT_INCIDENTS write
```

## Entity Definitions

### OperationsAgentDefinition (Fabric Item — `Configurations.json`)

The definition pushed to the Fabric REST API as the Operations Agent's item definition.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `goals` | string[] | ✓ | Business objectives (e.g., "Minimize unplanned equipment downtime") |
| `instructions` | string | ✓ | Natural-language monitoring instructions with KQL table schemas and thresholds |
| `dataSources` | object[] | ✓ | One entry: `{ "type": "KustoDatabase", "databaseId": "{kqlDatabaseId}" }` |
| `actions` | object[] | ✓ | One entry: `{ "kind": "PowerAutomateAction", "displayName": "Alert Foundry Agent", "parameters": {...} }` |
| `shouldRun` | boolean | ✓ | Whether the agent is active (default: `true`) |
| `recipient` | object | ○ | Teams notification recipient: `{ "type": "User", "id": "{userId}" }` |

**Action Parameters Schema** (within `actions[0].parameters`):

| Parameter | Type | Description |
|-----------|------|-------------|
| `EquipmentId` | string | Equipment or sensor ID that triggered the anomaly |
| `AnomalyType` | string | One of: `temperature_exceedance`, `excessive_downtime`, `oee_below_target`, `equipment_fault`, `yield_below_target` |
| `Value` | number | The metric value that triggered the anomaly |
| `Threshold` | number | The threshold that was breached |
| `Severity` | string | `low`, `medium`, `high`, or `critical` |

**Validation Rules**:
- `goals` must have at least 1 entry
- `instructions` must be non-empty
- `dataSources` must have exactly 1 entry with `type: "KustoDatabase"` and a valid `databaseId`
- `actions` must have at least 1 entry with `kind: "PowerAutomateAction"`

---

### AlertPayload (Runtime — chain passthrough)

The data packet passed from Operations Agent → Power Automate → Foundry REST API.

| Field | Type | Required | Source | Description |
|-------|------|----------|--------|-------------|
| `EquipmentId` | string | ✓ | Operations Agent | Equipment/sensor/line ID |
| `AnomalyType` | string | ✓ | Operations Agent | Type of anomaly detected |
| `Value` | number | ✓ | Operations Agent | The metric value that triggered the anomaly |
| `Threshold` | number | ✓ | Operations Agent | The threshold that was breached |
| `Severity` | string | ✓ | Operations Agent | `low`, `medium`, `high`, `critical` |
| `Timestamp` | string (ISO 8601) | ✓ | Power Automate | UTC timestamp added by the flow |

---

### FoundryAgent (Azure AI Foundry Prompt Agent)

The intelligent core that performs multi-system analysis.

| Aspect | Detail |
|--------|--------|
| **Type** | Prompt agent (no container, no hosting) |
| **SDK** | `azure-ai-projects` (`AgentsClient`) for deployment |
| **Invocation** | `POST {projectEndpoint}/openai/v1/responses` (synchronous) |
| **Model** | `gpt-4o` (configurable) |
| **Tools** | `fabric_dataagent_preview` + `file_search` (both server-side) |
| **Input** | Alert text as `input` field in REST request |
| **Output** | Structured markdown response (context + root cause + actions + summary) |

**Tool 1: `fabric_dataagent_preview`**

| Property | Value |
|----------|-------|
| Type | `fabric_dataagent_preview` |
| Connected to | Existing Fabric Data Agent (`SG_ManufacturingAgent` from 001) |
| Connection | Foundry project connection → Microsoft Fabric workspace + Data Agent artifact |
| Capabilities | Ontology GQL queries, KQL telemetry queries, semantic model queries |
| Execution | Server-side (Foundry handles internally) |

**Tool 2: `file_search`**

| Property | Value |
|----------|-------|
| Type | `file_search` |
| Vector store | Contains 8 KB articles (KB-001..KB-008) |
| File format | Markdown (`.md`) |
| Upload | At deploy time via `AgentsClient` vector store API |
| Execution | Server-side (Foundry handles internally) |

---

### IncidentReport (Delta Table — `FACT_INCIDENTS` in Lakehouse) — P3

The Foundry Agent's structured output, persisted for audit trail and reporting. Created by an optional Power Automate step (User Story 6, P3).

| Column | Delta Type | Nullable | Description |
|--------|-----------|----------|-------------|
| `IncidentId` | `STRING` | ✗ | UUID generated at write time |
| `Timestamp` | `TIMESTAMP` | ✗ | When anomaly was detected (from AlertPayload) |
| `AnomalyType` | `STRING` | ✗ | Type of anomaly |
| `Severity` | `STRING` | ✗ | `low`, `medium`, `high`, `critical` |
| `EquipmentId` | `STRING` | ✗ | Equipment ID from alert |
| `PlantId` | `STRING` | ✓ | Resolved via ontology by Foundry Agent |
| `LineId` | `STRING` | ✓ | Resolved via ontology by Foundry Agent |
| `TriggeringValue` | `DOUBLE` | ✗ | Metric value that triggered the anomaly |
| `Threshold` | `DOUBLE` | ✗ | Configured threshold |
| `AgentAnalysis` | `STRING` | ✗ | Full context analysis from Foundry Agent |
| `RecommendedActions` | `STRING` | ✗ | JSON array of prioritized corrective actions |
| `IncidentSummary` | `STRING` | ✗ | One-line summary from agent |
| `KBReferences` | `STRING` | ✓ | Comma-separated KB article IDs cited |
| `ResolutionStatus` | `STRING` | ✗ | Default: `open`. Values: `open`, `acknowledged`, `resolved` |
| `CreatedAt` | `TIMESTAMP` | ✗ | Row insertion timestamp |

**Relationships to Existing Schema**:
- `EquipmentId` → `DIM_EQUIPMENT.EquipmentId` (many-to-one)
- `PlantId` → `DIM_PLANT.PlantId` (many-to-one)
- `LineId` → `DIM_LINE.LineId` (many-to-one)

---

### FoundryAgentConfig (Configuration — `config.json` `foundryAgent` section)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `projectEndpoint` | string | ✓ | Azure AI Foundry project endpoint URL |
| `agentId` | string \| null | ○ | Agent ID (populated by deploy script) |
| `agentName` | string | ✓ | Agent display name (default: `SG-FoundryAgent`) |
| `model` | string | ✓ | Model deployment name (default: `gpt-4o`) |
| `fabricConnectionId` | string \| null | ○ | Foundry connection ID for Fabric Data Agent (populated manually after portal setup) |
| `vectorStoreId` | string \| null | ○ | Vector store ID for KB articles (populated by deploy script) |

### OperationsAgentConfig (Configuration — `config.json` `operationsAgent` section)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string \| null | ○ | Fabric Operations Agent item ID (populated by deploy script) |
| `displayName` | string | ✓ | Agent display name (default: `SG-OperationsAgent`) |
| `powerAutomateConnectionString` | string \| null | ○ | Reference to the Power Automate flow (populated manually) |
| `shouldRun` | boolean | ✓ | Whether agent is active (default: `true`) |
| `recipientUserId` | string \| null | ○ | Microsoft Entra user ID for Teams notifications |
| `thresholds` | object | ✓ | Anomaly detection thresholds |

**Thresholds Object**:

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `temperature_max` | number | `1100` | Max temperature in °C |
| `downtime_max_minutes` | number | `150` | Max consecutive non-Operating minutes |
| `oee_min` | number | `0.75` | Minimum OEE (0-1 scale) |
| `yield_min` | number | `0.85` | Minimum yield (0-1 scale). Yield = 1 − DefectRate |
| `fault_statuses` | string[] | `["Fault", "Maintenance"]` | Equipment status values that trigger fault alerts |

---

## KQL Table Column Reference (Actual Schema)

These are the actual KQL table columns that the Operations Agent monitors.

### SensorTelemetry
| Column | KQL Type | Notes |
|--------|---------|-------|
| `SensorId` | `string` | Entity key — temperature sensors: SG-SN-001, 002, 005, 011, 016, 019 |
| `Timestamp` | `datetime` | Ingestion time |
| `Value` | `real` | Sensor reading (°C, Pa, mm/s, etc.) |
| `Unit` | `string` | Measurement unit |
| `Quality` | `string` | Data quality indicator |

### EquipmentStatus
| Column | KQL Type | Notes |
|--------|---------|-------|
| `EquipmentId` | `string` | Entity key |
| `Timestamp` | `datetime` | Status snapshot time |
| `Status` | `string` | "Operating", "Idle", "Maintenance", "Fault" |
| `RunHours` | `real` | Cumulative run hours |
| `CycleCount` | `long` | Cumulative cycle count |

### ProductionMetrics
| Column | KQL Type | Notes |
|--------|---------|-------|
| `LineId` | `string` | Entity key |
| `Timestamp` | `datetime` | Metrics snapshot time |
| `OutputUnits` | `long` | Production output count |
| `DefectRate` | `real` | Defect rate (yield = 1 − DefectRate) |
| `OEE` | `real` | Overall Equipment Effectiveness (0–1) |
