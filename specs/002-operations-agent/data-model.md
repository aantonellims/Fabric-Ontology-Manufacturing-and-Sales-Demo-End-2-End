# Data Model: Fabric Operations Agent → Power Automate → Azure Function Wrapper → Microsoft Foundry Agent

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Entity Overview

```
┌───────────────────────┐     ┌──────────────────┐     ┌──────────────────────┐
│ OperationsAgentDef    │     │   AlertPayload   │     │ FoundryAgentWrapper  │
│ (Configurations.json) │────►│ (Power Automate  │────►│ (Azure Function)     │
│                       │     │  action params)  │     │                      │
│ • goals[]             │     │ • EquipmentId    │     │ • invoke loop        │
│ • instructions        │     │ • AnomalyType    │     │ • tool handlers:     │
│ • dataSources[]       │     │ • Value          │     │   query_ontology     │
│ • actions[]           │     │ • Threshold      │     │   query_telemetry    │
│ • shouldRun           │     │ • Severity       │     │   get_equipment_ctx  │
│ • recipient           │     │ • Timestamp      │     │ • returns response   │
└───────────────────────┘     └──────────────────┘     └──────────┬───────────┘
                                                                   │
                                                                   ▼
                              ┌──────────────────┐     ┌──────────────────────┐
                              │  IncidentReport  │◄────│ FoundryAgent         │
                              │ (Delta table row)│     │ (Prompt Agent)       │
                              │                  │     │                      │
                              │ • IncidentId     │     │ • system prompt      │
                              │ • AgentAnalysis  │     │ • function-calling   │
                              │ • Actions        │     │   tool definitions   │
                              │ • Summary        │     │ • gpt-4o model       │
                              └──────────────────┘     └──────────────────────┘

┌───────────────────────┐     ┌──────────────────┐     ┌──────────────────────┐
│ FoundryAgentConfig    │     │ OpsAgentConfig   │     │ AgentWrapperConfig   │
│ (config.json)         │     │ (config.json)    │     │ (config.json)        │
│                       │     │                  │     │                      │
│ • projectEndpoint     │     │ • id             │     │ • functionUrl        │
│ • agentId             │     │ • thresholds{}   │     │ • functionAppName    │
│ • agentName           │     │ • powerAutomate  │     │ • resourceGroup      │
│ • model               │     │   ConnectionStr  │     │                      │
└───────────────────────┘     └──────────────────┘     └──────────────────────┘
```

## Data Flow (End-to-End)

```
KQL Telemetry ──► Fabric Ops Agent ──► Power Automate ──► Azure Function Wrapper
                  (detects anomaly)    (passes params)     │
                                                           ├─► Foundry Agent API
                                                           │   (create thread/run)
                                                           │
                                                           ├─► [requires_action]
                                                           │   ├─► query_ontology → GQL API
                                                           │   ├─► query_telemetry → KQL API
                                                           │   └─► get_equipment_context → GQL API (multi-hop)
                                                           │
                                                           ├─► submit tool results → Foundry Agent
                                                           │
                                                           ├─► [completed] → get final message
                                                           │
                                                           └─► HTTP response → Power Automate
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

**Example `Configurations.json`**:
```json
{
  "goals": [
    "Minimize unplanned equipment downtime across all 5 Saint-Gobain manufacturing plants",
    "Prevent cascading failures by detecting early warning signals in sensor telemetry",
    "Maintain production quality standards — OEE above 75%, yield above 85%",
    "Alert operations teams immediately when equipment enters Fault or Maintenance status",
    "Monitor furnace and process temperatures to prevent thermal damage"
  ],
  "instructions": "You are monitoring a Saint-Gobain glass and building materials manufacturing operation with 5 plants, 12 production lines, 18 pieces of equipment, and 20 sensors.\n\nMonitor the following KQL tables in the connected database:\n\n1. **SensorTelemetry** — columns: SensorId, Timestamp, Value, Unit, Quality. Alert when Value > 1100 for temperature sensors (SG-SN-001, SG-SN-002, SG-SN-005, SG-SN-011, SG-SN-016, SG-SN-019). Severity: high if > 1100, critical if > 1200.\n\n2. **EquipmentStatus** — columns: EquipmentId, Timestamp, Status, RunHours, CycleCount. Alert when Status is 'Fault' or 'Maintenance'. Alert when non-Operating duration exceeds 150 minutes.\n\n3. **ProductionMetrics** — columns: LineId, Timestamp, OutputUnits, DefectRate, OEE. Alert when OEE < 0.75. Alert when (1 - DefectRate) < 0.85 (yield below target).\n\nWhen you detect an anomaly, trigger the Power Automate action with the EquipmentId (or SensorId/LineId mapped to its parent equipment), AnomalyType, the triggering Value, the Threshold, and the Severity level.\n\nAlso send a Teams notification to the configured recipient with a concise summary of the anomaly.",
  "dataSources": [
    { "type": "KustoDatabase", "databaseId": "{kqlDatabaseId}" }
  ],
  "actions": [
    {
      "kind": "PowerAutomateAction",
      "displayName": "Alert Foundry Agent",
      "parameters": {
        "EquipmentId": { "type": "string" },
        "AnomalyType": { "type": "string" },
        "Value": { "type": "number" },
        "Threshold": { "type": "number" },
        "Severity": { "type": "string" }
      }
    }
  ],
  "shouldRun": true,
  "recipient": { "type": "User", "id": "{recipientUserId}" }
}
```

**Validation Rules**:
- `goals` must have at least 1 entry
- `instructions` must be non-empty
- `dataSources` must have exactly 1 entry with `type: "KustoDatabase"` and a valid `databaseId`
- `actions` must have at least 1 entry with `kind: "PowerAutomateAction"`

---

### AlertPayload (Runtime — chain passthrough)

The data packet passed from Operations Agent → Power Automate → Azure Function Wrapper.

| Field | Type | Required | Source | Description |
|-------|------|----------|--------|-------------|
| `EquipmentId` | string | ✓ | Operations Agent | Equipment/sensor/line ID |
| `AnomalyType` | string | ✓ | Operations Agent | Type of anomaly detected |
| `Value` | number | ✓ | Operations Agent | The metric value that triggered the anomaly |
| `Threshold` | number | ✓ | Operations Agent | The threshold that was breached |
| `Severity` | string | ✓ | Operations Agent | `low`, `medium`, `high`, `critical` |
| `Timestamp` | string (ISO 8601) | ✓ | Power Automate | UTC timestamp added by the flow |

---

### FoundryAgentWrapper (Azure Function — `agent_wrapper/`)

The Azure Function that bridges Power Automate → Foundry Agent and hosts tool handlers.

| Aspect | Detail |
|--------|--------|
| **Runtime** | Azure Functions v4, Python 3.11+ |
| **Trigger** | HTTP (POST), anonymous auth (Function-level key) |
| **Input** | AlertPayload JSON body |
| **Output** | Foundry Agent's structured response (text) |
| **Timeout** | 60 seconds (configurable via `host.json`) |
| **Auth to Fabric** | `DefaultAzureCredential` (Function App managed identity) |
| **Auth to Foundry** | `DefaultAzureCredential` (same managed identity) |

**Invoke Loop State Machine**:
```
INIT → CREATE_THREAD → ADD_MESSAGE → CREATE_RUN → POLLING
  POLLING → if "requires_action" → EXECUTE_TOOLS → SUBMIT_RESULTS → POLLING
  POLLING → if "completed" → GET_MESSAGES → RETURN_RESPONSE
  POLLING → if "failed" → RETURN_ERROR
```

**Tool Handlers** (dispatched when `requires_action`):

| Tool Name | Calls | Returns |
|-----------|-------|---------|
| `query_ontology` | GQL API: `POST /workspaces/{wsId}/graphqlapis/{ontologyId}/graphql` | GQL query result JSON |
| `query_telemetry` | KQL API: `POST https://{queryServiceUri}/v1/rest/query` | KQL query result JSON |
| `get_equipment_context` | Multiple GQL queries (equipment → line → plant → siblings → sensors) | Consolidated context JSON |

**Application Settings** (configured at deploy time):
| Setting | Source |
|---------|--------|
| `FOUNDRY_PROJECT_ENDPOINT` | `config.json` → `foundryAgent.projectEndpoint` |
| `FOUNDRY_AGENT_ID` | `config.json` → `foundryAgent.agentId` |
| `FABRIC_WORKSPACE_ID` | `config.json` → `workspace.id` |
| `FABRIC_ONTOLOGY_ID` | `config.json` → `ontology.id` |
| `KQL_QUERY_URI` | `config.json` → `kqlDatabase.queryServiceUri` |
| `KQL_DATABASE_NAME` | `config.json` → `kqlDatabase.name` |

---

### IncidentReport (Delta Table — `FACT_INCIDENTS` in Lakehouse)

The Foundry Agent's structured output, persisted for audit trail and reporting.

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
| `ResolutionStatus` | `STRING` | ✗ | Default: `open`. Values: `open`, `acknowledged`, `resolved` |
| `AgentResponseTimeMs` | `LONG` | ✗ | End-to-end wrapper invocation latency in milliseconds |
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

### AgentWrapperConfig (Configuration — `config.json` `agentWrapper` section)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `functionUrl` | string \| null | ○ | Azure Function HTTP endpoint URL (populated by deploy script) |
| `functionAppName` | string | ✓ | Azure Function App name (default: `sg-agent-wrapper`) |
| `resourceGroup` | string | ✓ | Azure resource group for the Function App |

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

These are the actual KQL table columns that the Operations Agent monitors and the wrapper's `query_telemetry` tool queries.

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
