# Research: Fabric Operations Agent with Microsoft Foundry Integration

**Feature**: `002-operations-agent` | **Date**: 2026-04-08

## Decision 1: Anomaly Detection Mechanism

**Decision**: KQL-based anomaly detection queries executed by a Python monitor script, scheduled via Fabric Data Pipeline Notebook activity.

**Rationale**:
- Fabric Activator (Reflex/Data Activator) has evolving REST API support, but programmatic creation of reflex rules with KQL data sources is not well-documented for deployment automation scenarios.
- Constitution principle II (Fabric-Native, Script-First) requires all deployment via Python/PowerShell scripts. A KQL-query approach is fully scriptable — anomaly conditions are defined as parameterized KQL queries stored in `anomaly-rules.json`, deployed by `deploy_monitoring.py`.
- KQL is the natural query language for the Eventhouse data, and the project already has established KQL patterns (`create-tables.kql`, `validation-queries.kql`).
- A Fabric Data Pipeline with a Notebook activity provides scheduling (every 5 minutes) and logging. The Notebook runs the anomaly query logic and triggers the Foundry Agent when anomalies are detected.

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Fabric Activator (Reflex) | Limited REST API for programmatic rule deployment; GUI-oriented; breaks script-first principle |
| Eventstream-based triggers | Requires additional Eventstream infrastructure; existing data flows directly into KQL via `.ingest inline` or queued ingestion, not through Eventstream |
| Azure Functions with timer trigger | Adds non-Fabric infrastructure; moves compute outside Fabric capacity |
| KQL Continuous Export | Designed for data export, not real-time alerting; limited action options |

**Follow-up**: If Fabric Activator REST API matures to support full programmatic deployment (including KQL data sources and webhook actions), the monitor script can be refactored to deploy Activator rules instead. The anomaly query definitions in `anomaly-rules.json` remain the same.

---

## Decision 2: Foundry Agent Type

**Decision**: Azure AI Foundry **prompt agent** with function-calling tools, deployed via `azure-ai-projects` SDK.

**Rationale**:
- A prompt agent is the simplest deployment model — no Docker container, ACR, or hosting infrastructure required.
- Function-calling enables the agent to request tool execution (query ontology, query KQL) while the trigger script acts as the function-calling middleware.
- The `azure-ai-projects` SDK (`azure.ai.projects.aio` or `azure.ai.projects`) provides `AgentsClient` for creating agents with tool definitions.
- The system prompt embeds Saint-Gobain manufacturing context, ontology relationship model, and incident response procedures — giving the agent domain expertise without requiring uploaded files.
- Function-calling tools are defined as JSON schemas in `tools.json`, following the OpenAI function-calling format.

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| Hosted Agent (container) | Requires Docker build, ACR push, container management; overkill for this use case where tools are simple API calls |
| Prompt Agent with Code Interpreter | Code Interpreter runs sandboxed Python but cannot make external API calls to Fabric/Ontology endpoints |
| Azure Functions as tool backend | Adds Azure Functions infrastructure outside Fabric; increases deployment complexity |
| RAG / File Search agent | Ontology data is live (not static files); file search is not suitable for real-time graph traversal |

**SDK Package**: `azure-ai-projects>=1.0.0b10` (or latest stable). Install via `pip install azure-ai-projects azure-identity`.

**Agent Creation Pattern**:
```python
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

client = AIProjectClient(
    credential=DefaultAzureCredential(),
    endpoint="https://<foundry-endpoint>"
)
agent = client.agents.create_agent(
    model="gpt-4o",
    name="SG-OperationsAgent",
    instructions=system_prompt,
    tools=tool_definitions
)
```

---

## Decision 3: Integration Architecture (Trigger Pipeline)

**Decision**: Python trigger script executed by a Fabric Data Pipeline Notebook activity on a 5-minute schedule. The script runs KQL anomaly queries, invokes the Foundry Agent via SDK, and handles the function-calling loop.

**Rationale**:
- A Fabric Data Pipeline Notebook is a native scheduling mechanism that runs within the Fabric capacity — no external compute or webhook hosting needed.
- The Python Notebook can use `DefaultAzureCredential` for both Fabric API and Foundry SDK calls.
- The function-calling loop is handled in-process: when the agent returns a function call request, the script executes it (e.g., queries ontology GQL API or KQL), then feeds the result back to the agent.
- This pattern is consistent with the existing project: `ingest_sample_telemetry.py` and `deploy_data_agent.py` both use Python + Fabric REST API.

**Trigger Flow**:
```
Data Pipeline (5-min schedule)
  └─► Notebook Activity
        └─► monitor_and_trigger.py
              ├─ 1. Execute KQL anomaly queries
              ├─ 2. For each anomaly:
              │     ├─ Build AlertPayload
              │     ├─ Create thread with Foundry Agent
              │     ├─ Send alert + handle function-call loop
              │     │     ├─ Agent requests: query_ontology(equipmentId)
              │     │     ├─ Script executes: Fabric Ontology GQL API
              │     │     ├─ Agent requests: query_telemetry(sensorId, timeRange)
              │     │     ├─ Script executes: KQL query
              │     │     └─ Agent produces: IncidentReport
              │     └─ Persist IncidentReport to FACT_INCIDENTS
              └─ 3. Log summary (anomalies detected, agent invocations, errors)
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| HTTP webhook endpoint | Requires hosting an HTTP endpoint (Azure Function or App Service); external to Fabric |
| Fabric Activator action | Coupled to Decision 1 — if Activator isn't used for detection, it can't be used for triggering |
| Event-driven (Event Grid) | Adds Azure Event Grid infrastructure; KQL tables don't natively emit events |
| Power Automate flow | GUI-based; breaks script-first principle; limited Python/API integration |

---

## Decision 4: KQL Schema Mapping for Anomaly Rules

**Decision**: Anomaly rules use actual KQL table column names, with explicit mapping documented for spec-referenced fields.

**Rationale**: The spec references field names from the ontology data bindings (e.g., `DownTimeMinutes`, `OperatingStatus`) which differ from the actual KQL table columns. Anomaly detection queries run directly against KQL tables and must use the actual schema.

**Schema Mapping**:

| Spec Reference | Anomaly Type | Actual KQL Table | Actual Column | KQL Query Pattern |
|---------------|-------------|-----------------|--------------|-------------------|
| Temperature > threshold | `temperature_exceedance` | `SensorTelemetry` | `Value` | `SensorTelemetry \| where Value > {threshold} \| where Timestamp > ago({window})` — filtered by sensor type (temperature sensors: SG-SN-001, SG-SN-002, SG-SN-005, SG-SN-011, SG-SN-016, SG-SN-019) |
| DownTimeMinutes > threshold | `excessive_downtime` | `EquipmentStatus` | `RunHours` | Equipment downtime inferred from `Status != "Operating"` duration within evaluation window. RunHours tracks cumulative run time, not downtime. Alternative: count consecutive non-Operating status snapshots × interval. |
| OEE < threshold | `oee_below_target` | `ProductionMetrics` | `OEE` | `ProductionMetrics \| where OEE < {threshold} \| where Timestamp > ago({window})` |
| OperatingStatus = Fault/Maintenance | `equipment_fault` | `EquipmentStatus` | `Status` | `EquipmentStatus \| where Status in ("Fault", "Maintenance") \| where Timestamp > ago({window})` — note: actual statuses are "Operating", "Idle", "Maintenance" (no "Fault" in sample data; simulator uses weighted choices) |
| Yield < threshold | `yield_below_target` | `ProductionMetrics` | `DefectRate` | Yield = `1 - DefectRate`. Query: `ProductionMetrics \| where (1.0 - DefectRate) < {threshold} \| where Timestamp > ago({window})` |

**Key Findings**:
- The `EquipmentStatus` table has columns `Status`, `RunHours`, `CycleCount` — NOT `OperatingStatus`, `RunTimeMinutes`, `DownTimeMinutes`. The ontology maps these differently via data bindings.
- The `SensorTelemetry` table doesn't include sensor type — to identify temperature sensors, the anomaly query needs a predefined list of temperature sensor IDs (or join with ontology/Lakehouse data).
- "Fault" status is specified in the spec but not in the sample data generator (`statuses = ["Operating", "Operating", "Operating", "Operating", "Idle", "Maintenance"]`). The Fault status should be added to the simulator/sample data, or the anomaly rule should be adjusted to trigger on "Maintenance" as the fault equivalent.
- Default thresholds in the spec align well: `temperature_max=1100` corresponds to sensor max ranges (SG-SN-001 has max 1120°C).

---

## Decision 5: Incident Report Persistence

**Decision**: Incident reports persisted as rows in a new `FACT_INCIDENTS` Delta table in the existing Lakehouse.

**Rationale**:
- The existing star schema stores operational data in the Lakehouse. Adding incidents there enables Power BI reporting on anomaly history alongside production, OEE, and work order data.
- Delta table format provides ACID transactions, schema enforcement, and time travel — suitable for audit trail requirements.
- The Lakehouse already has dimension tables (DIM_PLANT, DIM_EQUIPMENT) that can be joined with incidents for contextual reporting.

**Table Schema** (see [data-model.md](data-model.md) for full definition):
```
FACT_INCIDENTS (
    IncidentId: string,         -- UUID
    Timestamp: datetime,        -- When anomaly was detected
    AnomalyType: string,        -- temperature_exceedance, excessive_downtime, etc.
    Severity: string,           -- low, medium, high, critical
    EquipmentId: string,        -- FK to DIM_EQUIPMENT
    PlantId: string,            -- FK to DIM_PLANT (resolved from equipment hierarchy)
    LineId: string,             -- FK to DIM_LINE (resolved from equipment hierarchy)
    TriggeringValue: double,    -- The metric value that triggered the anomaly
    Threshold: double,          -- The threshold that was breached
    AgentAnalysis: string,      -- Full text of agent's context analysis
    RecommendedActions: string, -- JSON array of recommended actions
    IncidentSummary: string,    -- One-line summary from agent
    ResolutionStatus: string,   -- open, acknowledged, resolved
    AgentResponseTimeMs: long   -- Agent response latency
)
```

**Alternatives Considered**:
| Alternative | Rejected Because |
|-------------|-----------------|
| KQL table in Eventhouse | Eventhouse is for time-series telemetry; incidents are structured events better suited for Lakehouse; KQL has limited update semantics for resolution status |
| Separate Lakehouse | Creates resource sprawl; violates single-Lakehouse convention from 001 |
| JSON files in OneLake | No schema enforcement, no query capability, no Power BI integration |
| Azure Cosmos DB | Adds non-Fabric infrastructure; breaks Fabric-native principle |

---

## Decision 6: Temperature Sensor Identification

**Decision**: Maintain a static list of temperature sensor IDs in `anomaly-rules.json`, derived from the ontology's sensor entity definitions.

**Rationale**:
- The `SensorTelemetry` KQL table doesn't include sensor type — only `SensorId`, `Value`, `Unit`, `Quality`.
- To detect temperature anomalies, we need to know which sensors are temperature sensors.
- The existing sensor data (`sensors.csv`) includes `SensorType` (Temperature, Pressure, Vibration, etc.).
- Rather than joining with Lakehouse at query time (cross-store join complexity), the deploy script reads `sensors.csv` and extracts temperature sensor IDs into the anomaly rule configuration.
- This list is updated on each deployment run, ensuring consistency with the master data.

**Temperature Sensors** (from `sensors.csv`):
Sensors with `SensorType = "Temperature"`: SG-SN-001, SG-SN-002, SG-SN-005, SG-SN-011, SG-SN-016, SG-SN-019 (float bath, annealing, CVD, cupola, bending furnace temperatures).
