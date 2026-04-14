# Feature Specification: Fabric Operations Agent → Power Automate → Microsoft Foundry Agent

**Feature Branch**: `002-operations-agent`  
**Created**: 2026-04-08  
**Updated**: 2026-04-10  
**Status**: Implemented & Demo-Validated  
**Input**: Deploy a Fabric Operations Agent (native RTI item) that monitors real-time KQL data, triggers a Power Automate flow as a custom action, which calls a Microsoft Foundry Agent (backed by the existing Fabric Data Agent for ontology/data access + a knowledge index for resolution procedures).

> **Implementation Status**: All three tiers deployed and validated end-to-end on 2026-04-10. Operations Agent detects anomalies across 4 rule types (Sensor Temperature, Equipment Fault, Production Line OEE, Maintenance Status), triggers Power Automate, which invokes the Foundry Agent. The Foundry Agent successfully queries the Fabric Data Agent for ontology hierarchy resolution (e.g., SG-SN-003 → Float Bath → Float Line 1 → Saint-Gobain Aachen Flat Glass) and searches KB articles for resolution procedures.

## Architecture Overview

This feature adds a **three-tier agentic pipeline** on top of the existing 001-ontology-e2e deployment:

1. **Fabric Operations Agent** (native Fabric RTI item): A dedicated Fabric item (`type: OperationsAgent`) configured with business goals, monitoring instructions, and a KQL database data source. The agent autonomously monitors telemetry data in the Eventhouse, generates a playbook of rules/conditions (an internal operational plan from goals/instructions), and decides when to trigger actions. It communicates proactively via Microsoft Teams.

2. **Power Automate Flow** (custom action): When the Operations Agent detects an anomaly and decides to act, it invokes a `PowerAutomateAction` — a custom action wired to a Power Automate flow. The flow receives 5 alert parameters (`EquipmentId`, `AnomalyType`, `Value`, `Threshold`, `Severity` — accessed via `triggerBody()?['inputFields']`) and calls the Foundry Agent using the native **Invoke Agent** action (Azure AI Foundry connector). The flow then captures the agent's response in an `AgentOutput` variable, loops over output items, and sends an email with the structured analysis.

3. **Microsoft Foundry Agent** (multi-system intelligent agent): A prompt agent deployed in Azure AI Foundry with two tool integrations:
   - **Fabric Data Agent tool** (`fabric_dataagent_preview`): Connects to the **existing Fabric Data Agent** (deployed in 001-ontology-e2e) — the same agent that already knows the ontology, KQL telemetry tables, and semantic model. No custom tool handlers needed — the Foundry Agent delegates data queries to the Fabric Data Agent natively.
   - **File search tool** (`file_search`): A knowledge index containing 8 KB articles with equipment-specific resolution procedures, root cause checklists, and historical incident data.

**Why no Azure Function wrapper?** Power Automate uses the native **Invoke Agent** connector to call the Foundry Agent directly — a single synchronous call. The Fabric Data Agent tool is handled server-side by Foundry — no custom invoke loop or tool handler code needed.

**Relationship to 001-ontology-e2e**: Additive — the Foundry Agent uses the **existing Fabric Data Agent** (SG_ManufacturingAgent) as its data access layer. The Data Agent already has ontology-only data source with GQL, KQL, and semantic model access.

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        002 — Operations Agent Layer                      │
│                                                                          │
│  ┌──────────────────┐    ┌──────────────────┐    ┌────────────────────┐  │
│  │ Fabric Operations│    │  Power Automate  │    │  Foundry Agent     │  │
│  │ Agent (RTI item) │───►│  Flow (custom    │───►│  (Azure AI         │  │
│  │                  │    │  action)         │    │   Foundry)         │  │
│  │ • monitors KQL   │    │                  │    │                    │  │
│  │ • detects anomaly│    │ • receives alert │    │ Tools:             │  │
│  │ • Teams notify   │    │   parameters     │    │ • Fabric Data Agent│  │
│  │ • triggers action│    │ • POST /openai/  │    │   (ontology, KQL,  │  │
│  └────────┬─────────┘    │   v1/responses   │    │    semantic model) │  │
│           │ reads         └──────────────────┘    │ • File Search (KB) │  │
│  ┌────────▼───────────────────────────────────────┤                    │  │
│  │           Existing 001-ontology-e2e            │ KB-001..KB-008     │  │
│  │  Eventhouse │ Ontology │ Lakehouse│ Data Agent │ resolution docs    │  │
│  └────────────────────────────────────────────────┴────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────┘
```

### Demo Scenario — "What a multi-system agent can do"

In a glass manufacturing plant, a sensor on a furnace coating line reports temperature 1180°C (above the 1100°C threshold). The chain of events:

1. **Fabric Operations Agent** detects the anomaly in its next evaluation cycle, sends a Teams notification to the plant manager, and triggers the Power Automate custom action with parameters: `EquipmentId=SG-EQ-003, AnomalyType=temperature_exceedance, Value=1180, Threshold=1100, Severity=critical`.

2. **Power Automate** receives the trigger, formats the payload, and calls the Foundry Agent via HTTP.

3. **Foundry Agent** performs multi-system analysis:
   - **Queries the Fabric Data Agent** (via the `fabric_dataagent_preview` tool): The Data Agent resolves SG-EQ-003 → "Tin Bath Heater" → "Float Line 1" → "Saint-Gobain Aachen Flat Glass" plant. Finds sibling equipment (SG-EQ-001 Float Bath, SG-EQ-002 Annealing Lehr) and associated sensors on the same line.
   - **Searches the knowledge base** (via `file_search` tool): Finds KB-001 (Float Bath Temperature Exceedance) which covers Tin Bath Heater issues, root cause checklists, and specific action procedures.
   - **Telemetry analysis**: Uses the Fabric Data Agent to query recent KQL data — discovers the Annealing Lehr (SG-EQ-002) also shows elevated Zone 1 temps (SG-SN-005 >620°C) → shared cooling circuit may be compromised (per KB-001, "Historical Incidents 2025-09-08").
   - **Root cause analysis**: Correlates temperature spike with recent equipment status changes — identifies that a cooling system went into "Maintenance" 30 minutes ago.
   - **Corrective actions**: (1) Emergency — reduce furnace load by 20%, (2) Short-term — dispatch maintenance to inspect cooling system, (3) Long-term — schedule predictive maintenance for all cooling units on line.
   - **Incident report**: Generates a structured report with severity, affected equipment tree, timeline, root cause hypothesis, and action plan.
   - **Downstream actions**: Creates a work order in the ERP/CMMS system, updates the maintenance schedule, notifies the line supervisor via Teams.

## User Scenarios & Testing

### User Story 1 — Deploy Fabric Operations Agent (Priority: P1)

As a manufacturing operations engineer, I can deploy a Fabric Operations Agent item that monitors the KQL database for anomalies in sensor telemetry, equipment status, and production metrics, and autonomously triggers actions when it detects problems.

**Why this priority**: The Operations Agent is the entry point of the entire pipeline. Without it, nothing triggers.

**Independent Test**: Deploy the Operations Agent via the Fabric REST API (`/items` with `type: OperationsAgent` and `Configurations.json` definition), then verify it appears in the workspace, has the correct data source (KQL database), and starts monitoring.

**Acceptance Scenarios**:

1. **Given** the Eventhouse and KQL database exist with telemetry data, **When** I run `deploy/Deploy-OperationsAgent.ps1`, **Then** a Fabric Operations Agent item is created in the workspace via the REST API with the correct `Configurations.json` definition.
2. **Given** the Operations Agent definition, **Then** it contains:
   - `goals`: Manufacturing-specific business objectives (reduce downtime, prevent cascading failures, maintain quality standards)
   - `instructions`: Monitoring rules for the 5 anomaly types (temperature >threshold, downtime >threshold, OEE <threshold, fault/maintenance status, yield below threshold)
   - `dataSources`: One entry of `type: "KustoDatabase"` pointing to the existing KQL database
   - `actions`: One `PowerAutomateAction` entry with parameters (EquipmentId, AnomalyType, Value, Threshold, Severity)
3. **Given** the agent is deployed and started (`shouldRun: true`), **When** telemetry with Temperature >1100°C is ingested into KQL, **Then** the agent detects the condition and triggers its Power Automate action.
4. **Given** the agent is running, **When** telemetry values are within normal ranges, **Then** no actions are triggered (no false positives).
5. **Given** the agent is deployed, **Then** the agent ID is saved to `config.json` under `operationsAgent.id`.
6. **Given** the agent already exists, **When** I re-run the deployment script, **Then** the definition is updated in place (idempotent via `updateDefinition` API).
7. **Given** the agent is configured with a recipient, **Then** it sends proactive Teams notifications via the Fabric Operations Agent Teams app when anomalies are detected.

---

### User Story 2 — Configure Power Automate Custom Action (Priority: P1)

As a manufacturing operations engineer, I can configure a Power Automate flow that receives alert parameters from the Operations Agent and invokes the Foundry Agent via HTTP.

**Why this priority**: Power Automate is the bridge between Fabric's native Operations Agent and the external Foundry Agent. Without it, detected anomalies can't reach the intelligent agent.

**Independent Test**: Trigger the Power Automate flow manually with sample parameters and verify it calls the Foundry Agent endpoint and returns a response.

**Acceptance Scenarios**:

1. **Given** the Operations Agent action is of `kind: "PowerAutomateAction"`, **When** I configure the custom action in Fabric, **Then** the connection string links to a Power Automate flow with the Fabric Activator trigger connector.
2. **Given** the flow is created, **Then** it accepts these dynamic parameters from the Operations Agent (via `triggerBody()?['inputFields']`): `EquipmentId` (string), `AnomalyType` (string), `Value` (string), `Threshold` (string), `Severity` (string: low/medium/high/critical). **Note**: These parameters must be explicitly defined in the Operations Agent's action definition in the portal.
3. **Given** the flow receives parameters, **When** it executes, **Then** it calls the Foundry Agent using the native **Invoke Agent** action (Azure AI Foundry connector) with the alert parameters formatted as a natural-language prompt input and the agent name `SG-FoundryAgent`.
4. **Given** the Foundry Agent returns a response, **Then** the flow captures it in an `AgentOutput` variable, loops over output items via **Apply to each**, checks a **Condition** for non-empty content, and sends an **email (V2)** with the analysis in the True branch.
5. **Given** the Foundry Agent is unreachable, **When** the flow attempts the Invoke Agent call, **Then** Power Automate's built-in retry policy handles retries (configurable).
6. **Given** the flow is set up, **Then** the Power Automate connection string is documented in `config.json` under `operationsAgent.powerAutomateConnectionString` for reference.

---

### User Story 3 — Deploy Foundry Agent with Multi-System Capabilities (Priority: P1)

As a manufacturing operations engineer, I can deploy a Microsoft Foundry Agent that receives anomaly alerts and performs intelligent multi-system analysis — querying the ontology, analyzing telemetry context, generating root cause hypotheses, recommending corrective actions, and triggering downstream systems.

**Why this priority**: The Foundry Agent is the intelligent core that transforms a simple alert into a comprehensive incident response. This is what makes the demo compelling.

**Independent Test**: Deploy the Foundry Agent, then invoke it directly (via SDK or HTTP) with a sample alert payload. Verify it returns a structured response with ontology-based context, root cause analysis, and multi-step corrective actions.

**Acceptance Scenarios**:

1. **Given** the ontology and Data Agent are deployed (001), **When** I run `deploy/deploy_foundry_agent.py`, **Then** a prompt agent is created in Azure AI Foundry with:
   - A `fabric_dataagent_preview` tool connected to the existing Fabric Data Agent (SG_ManufacturingAgent)
   - A `file_search` tool with a knowledge index (vector store) containing 8 KB articles
   - A system prompt with manufacturing domain context and response format instructions
2. **Given** the agent is deployed, **When** I invoke it with `{"equipmentId": "SG-EQ-003", "anomalyType": "temperature_exceedance", "value": 1180, "threshold": 1100, "severity": "critical"}`, **Then** the agent returns a structured JSON response with: context analysis, root cause hypothesis, corrective actions (immediate/short-term/long-term), and an incident summary.
3. **Given** the agent receives an alert, **Then** it uses the **Fabric Data Agent tool** (`fabric_dataagent_preview`) to query the ontology and resolve the equipment hierarchy: equipment → parent line → parent plant, sibling equipment on the same line, associated sensors. The Fabric Data Agent handles GQL, KQL, and semantic model queries natively — no custom tool handlers needed.
4. **Given** the agent has ontology context, **Then** it checks related equipment telemetry to detect potential cascading failures (e.g., cooling system in Maintenance while furnace temperature spikes).
5. **Given** the agent generates corrective actions, **Then** actions are categorized by urgency: `immediate` (e.g., reduce load), `short_term` (e.g., dispatch maintenance), `long_term` (e.g., schedule predictive maintenance).
6. **Given** the agent is deployed, **Then** its system prompt includes:
   - Saint-Gobain manufacturing domain context (glass production, 5 plants, product types)
   - The ontology entity model (Plant→Line→Equipment→Sensor) and relationship types
   - Instructions to always query the ontology AND search the knowledge base before recommending actions
   - Output format specification (structured JSON with sections for context, root_cause, actions, incident, kb_references)
7. **Given** the agent is deployed, **Then** it has two tool integrations:
   - `fabric_dataagent_preview`: Connected to the existing Fabric Data Agent (SG_ManufacturingAgent) via a Foundry project connection. The Data Agent handles ontology GQL queries, KQL telemetry queries, and semantic model queries natively.
   - `file_search`: A vector store knowledge index containing 8 KB articles for equipment-specific resolution procedures.
8. **Given** the agent is deployed, **Then** it has a knowledge index (file search) containing 8 KB articles covering: float bath temperature exceedance (KB-001), equipment fault cascades (KB-002), OEE degradation (KB-003), cupola furnace/fiberizing (KB-004), automotive glass bending/tempering (KB-005), coating sputter/CVD (KB-006), mortar mixer/bagging (KB-007), and laminating autoclave/PVB (KB-008).
9. **Given** the agent receives a temperature exceedance alert for SG-EQ-001, **When** it generates corrective actions, **Then** it cites KB-001 and includes specific procedures from that article (e.g., "reduce heater power by 15–20%", "check SG-SN-008 Heater Power").
10. **Given** the agent receives an alert for equipment not covered by a specific KB article, **Then** it falls back to the general fault cascade procedures (KB-002) and OEE analysis (KB-003).
8. **Given** the agent already exists, **When** I re-run deployment, **Then** it updates without duplication (idempotent).
9. **Given** the agent is deployed, **Then** the Foundry project endpoint and agent name are saved to `config.json` under `foundryAgent`.

---

### User Story 4 — End-to-End Pipeline Validation (Priority: P1)

As a demo engineer, I can demonstrate the full chain: anomalous telemetry → Operations Agent detection → Power Automate trigger → Foundry Agent analysis → multi-system response.

**Why this priority**: The demo value is in the end-to-end experience. If any link in the chain is broken, the demo fails.

**Independent Test**: Ingest a SensorTelemetry row with Temperature=1200°C. Verify: (1) Operations Agent detects it in Teams, (2) Power Automate flow runs, (3) Foundry Agent returns a response with ontology context.

**Acceptance Scenarios**:

1. **Given** all three components are deployed (Operations Agent, Power Automate flow, Foundry Agent), **When** I ingest anomalous telemetry data, **Then** the full chain executes end-to-end.
2. **Given** the chain executes, **Then** the Operations Agent sends a Teams notification with anomaly context.
3. **Given** the chain executes, **Then** the Power Automate flow logs show a successful run with the alert parameters.
4. **Given** the chain executes, **Then** the Foundry Agent returns a structured response including equipment hierarchy, root cause analysis, and corrective actions.
5. **Given** the full pipeline, **Then** end-to-end latency from data ingestion to Foundry Agent response is under 5 minutes (dominated by Operations Agent evaluation cycle).

---

### User Story 5 — Configure Alert Thresholds & Agent Goals (Priority: P2)

As a manufacturing operations engineer, I can customize the Operations Agent's business goals, monitoring instructions, and alert thresholds without modifying code, so that different plants or domains can reuse this pattern.

**Why this priority**: Configurable thresholds enable reuse, but the feature works with hardcoded manufacturing defaults if not implemented.

**Acceptance Scenarios**:

1. **Given** `config.json` has an `operationsAgent.thresholds` section, **When** I deploy the Operations Agent, **Then** the goals and instructions in `Configurations.json` use the configured thresholds.
2. **Given** no thresholds section exists, **Then** sensible defaults are used: temperature_max=1100, downtime_max_minutes=150, oee_min=0.75, yield_min=0.85.
3. **Given** threshold configuration, **Then** the following are configurable: `temperature_max`, `downtime_max_minutes`, `oee_min`, `yield_min`, `fault_statuses` (list of status strings).

---

### User Story 6 — Foundry Agent Multi-System Actions (Priority: P3)

As a plant manager, I want the Foundry Agent to not just analyze alerts but also take actions across systems — creating work orders, updating maintenance schedules, notifying specific teams, and logging incidents — so that the response is fully automated.

**Why this priority**: Multi-system actions demonstrate the full potential of the agentic pipeline but require external system integration that may not be available in every demo environment.

**Acceptance Scenarios**:

1. **Given** the Foundry Agent receives a critical alert, **Then** it generates a structured incident report and logs it to the Lakehouse `FACT_INCIDENTS` Delta table.
2. **Given** the Foundry Agent generates corrective actions, **Then** each action includes: action type, urgency level, responsible team, description, and estimated impact.
3. **Given** the Foundry Agent has access to a notification tool, **When** severity is "critical", **Then** it sends a Teams adaptive card to the configured plant manager channel with the incident summary and recommended actions.
4. **Given** the Foundry Agent generates a work order recommendation, **Then** the work order payload includes: equipment ID, line, plant, maintenance type, priority, estimated duration, and a description derived from the root cause analysis.

---

### Edge Cases

- What happens when the Foundry Agent endpoint is unavailable? → Power Automate flow retries per its configured retry policy. Operations Agent continues monitoring independently.
- What happens when two anomalies fire for the same equipment within the same evaluation cycle? → Operations Agent may batch them. Each distinct anomaly type gets its own action trigger with separate parameters.
- What happens when the ontology is not deployed? → Foundry Agent operates in degraded mode — still processes the alert and generates basic recommendations, but cannot resolve equipment hierarchy.
- What happens when KQL tables have no data? → Operations Agent has nothing to evaluate — no false positives. Deployment itself succeeds with empty tables.
- What happens when `config.json` has invalid threshold values? → Deployment script validates thresholds before generating the `Configurations.json` and fails with a descriptive error.
- What happens when Fabric capacity is paused? → Operations Agent stops evaluating. When capacity resumes, agent resumes from current point — no backfill.
- What happens when the Power Automate flow connection expires? → Action invocation fails. Operations Agent still sends Teams notifications. Flow connection needs manual re-authentication.
- What happens when both sample data AND live simulator are producing telemetry? → Both coexist in KQL. Operations Agent evaluates all rows regardless of source.

## Requirements

### Functional Requirements

#### Fabric Operations Agent (Monitoring Layer)

- **FR-001**: System MUST deploy a Fabric Operations Agent item (`type: OperationsAgent`) via the Fabric REST API with a `Configurations.json` definition containing goals, instructions, a KQL database data source, and a Power Automate custom action.
- **FR-002**: The Operations Agent's instructions MUST define monitoring rules for 5 anomaly types: temperature exceedance, excessive downtime, OEE below target, equipment fault/maintenance status, and production yield below threshold.
- **FR-003**: The Operations Agent MUST use the existing Eventhouse KQL database as its single data source (`type: "KustoDatabase"`).
- **FR-004**: The Operations Agent's custom action MUST be of `kind: "PowerAutomateAction"` with parameters: EquipmentId, AnomalyType, Value, Threshold, Severity.

#### Power Automate Integration (Bridge Layer)

- **FR-005**: A Power Automate flow MUST be created with the **"When an activator rule is triggered"** trigger (Fabric Activator connector), accepting the Operations Agent's 5 action parameters: EquipmentId, AnomalyType, Value, Threshold, Severity (all strings, accessed via `triggerBody()?['inputFields']`).
- **FR-006**: The Power Automate flow MUST call the Foundry Agent using the native **Invoke Agent** action (Azure AI Foundry connector), selecting `SG-FoundryAgent` and passing the alert parameters formatted as a natural-language input prompt. The flow then captures the response in an `AgentOutput` variable, loops via **Apply to each** with a **Condition** check, and sends an **email (V2)** with the Foundry Agent's structured analysis.
- **FR-007**: The Power Automate flow MUST handle errors gracefully — configuring retry policies and logging failures without blocking the Operations Agent's monitoring loop.

#### Foundry Agent (Intelligent Response Layer)

- **FR-008**: System MUST deploy a Microsoft Foundry prompt agent in Azure AI Foundry with a system prompt containing Saint-Gobain manufacturing domain context and the ontology relationship model.
- **FR-009**: The Foundry Agent MUST be configured with a `fabric_dataagent_preview` tool connected to the existing Fabric Data Agent (SG_ManufacturingAgent, deployed in 001) via a Foundry project connection. This provides the agent with native access to ontology GQL queries, KQL telemetry queries, and semantic model queries — no custom tool handlers needed.
- **FR-010**: The Foundry Agent MUST be configured with a `file_search` tool backed by a vector store knowledge index containing 8 KB articles (`KB-001` through `KB-008`) with equipment-specific resolution procedures, root cause checklists, and historical incidents.
- **FR-011**: The Foundry Agent MUST return a structured response containing: context analysis, root cause hypothesis, corrective actions (immediate/short-term/long-term), an incident summary, and KB article references.
- **FR-012**: The Foundry Agent MUST query the existing Fabric Data Agent to resolve equipment relationships — parent line, parent plant, sibling equipment, and associated sensors — before recommending actions.
- **FR-012b**: The Foundry Agent MUST search the knowledge index for applicable KB articles and cite specific KB article IDs and procedures in its response.

#### Configuration

- **FR-013**: Alert thresholds MUST be configurable via `config.json` under an `operationsAgent.thresholds` section, with sensible defaults when not specified.
- **FR-014**: Foundry Agent project endpoint, agent name, and Fabric connection ID MUST be stored in `config.json` under a `foundryAgent` section.
- **FR-015**: Operations Agent ID and Power Automate connection reference MUST be stored in `config.json` under an `operationsAgent` section.

#### Deployment

- **FR-016**: All deployment scripts MUST follow existing patterns: Python scripts for API calls, PowerShell wrappers for orchestration, `DefaultAzureCredential` for authentication.
- **FR-017**: Deployment MUST NOT modify any existing 001-ontology-e2e resources (except the Fabric Data Agent must be **published** for Foundry integration).
- **FR-018**: All deployment scripts MUST be idempotent.

### Key Entities

- **OperationsAgent**: Fabric RTI item — `Configurations.json` with goals, instructions, dataSources (KustoDatabase), actions (PowerAutomateAction), playbook, shouldRun state.
- **PowerAutomateFlow**: The bridge — Fabric Activator trigger ("When an activator rule is triggered") → Invoke Agent (AI Foundry connector, `SG-FoundryAgent`) → AgentOutput variable → Apply to each → Condition → Send email (V2).
- **FoundryAgent**: Azure AI Foundry prompt agent — system prompt, `fabric_dataagent_preview` tool (connected to existing Fabric Data Agent), `file_search` tool (KB articles knowledge index), manufacturing domain context.
- **FabricDataAgent**: The existing Data Agent from 001 (SG_ManufacturingAgent) — already configured with ontology-only data source, GQL, KQL, and semantic model access. Used by the Foundry Agent as a native tool.
- **AlertPayload**: Parameters passed through the chain — EquipmentId, AnomalyType, Value, Threshold, Severity, Timestamp.
- **IncidentReport**: Foundry Agent's structured output — context analysis, root cause, corrective actions, incident summary, affected equipment tree.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Operations Agent detects anomalies and triggers its Power Automate action when threshold-breaching telemetry is ingested into KQL.
- **SC-002**: Power Automate flow successfully invokes the Foundry Agent endpoint and passes all alert parameters.
- **SC-003**: Foundry Agent produces a structured response (context + root cause + corrective actions + incident summary) for 100% of received alerts.
- **SC-004**: End-to-end pipeline (ingestion → detection → trigger → analysis → response) completes within 5 minutes.
- **SC-005**: Zero false positives when all telemetry values are within normal ranges during a 24-hour test period.
- **SC-006**: Foundry Agent correctly resolves equipment hierarchy (equipment → line → plant) for all 5 plants via the Fabric Data Agent tool.
- **SC-007**: Re-running full deployment on an existing environment completes without errors (idempotent).
- **SC-008**: Operations Agent sends Teams notifications via the Fabric Operations Agent Teams app when anomalies are detected.
- **SC-009**: Foundry Agent cites relevant KB articles in its responses when handling equipment-specific anomalies.

## Implementation Learnings (2026-04-10)

Key findings from the end-to-end implementation and validation:

### Critical: Operations Agent API Deploy is Destructive

**DO NOT re-deploy the Operations Agent via `deploy/deploy_operations_agent.py` after portal setup is done.** The Fabric REST API `updateDefinition` call **wipes the playbook, action connection, recipient, and shouldRun state**. After the initial script deploy:
1. Open the Operations Agent in Fabric Portal
2. Paste/update the instructions manually
3. Click "Generate Playbook" to create rules
4. Reconnect the Power Automate flow action
5. Set the recipient
6. Start the agent

If you accidentally re-deploy via API, you must repeat steps 1-6.

### Power Automate Parameter Mapping

- Parameters are accessed via `triggerBody()?['inputFields']` in Power Automate expressions
- The Operations Agent instructions must explicitly state column-to-parameter mapping: "EquipmentId set to the SensorId column value, Value set to the Value column value"
- Without explicit mapping, the playbook sends empty parameter values

### Operations Agent Playbook

- The Operations Agent auto-generates a playbook from the natural-language instructions
- The playbook contains "RuleDefinitions" — each rule maps to a KQL query condition
- Successfully generated 4 rules: Sensor Temperature, Equipment Fault, Production Line OEE, Maintenance Status
- The playbook is an internal artifact; it cannot be set via the API definition

### Foundry Agent Data Agent Tool

- The `fabric_dataagent_preview` tool successfully resolves the full ontology hierarchy
- Example trace: SG-SN-003 → Tin Level sensor → Float Bath (SG-EQ-001) → Float Line 1 (SG-LN-001) → Saint-Gobain Aachen Flat Glass (SG-PLT-001)
- Sibling sensor/equipment resolution may be limited by query complexity — the Data Agent returns what it can resolve in one round-trip
- The Foundry Agent system prompt includes Equipment Downtime Cost Reference (€/hr by equipment) and cascading failure detection steps

### Testing with Real Ontology Data

When injecting test anomalies, always use sensor/equipment IDs that exist in the ontology:
- Valid sensor IDs: SG-SN-001 through SG-SN-020 (see `ontologies/SaintGobain/data/sensors.csv`)
- Valid equipment IDs: SG-EQ-001 through SG-EQ-018 (see `ontologies/SaintGobain/data/equipment.csv`)
- Valid line IDs: SG-LN-001 through SG-LN-012
- Use `tests/inject_anomalies.py` for quick anomaly injection

**⚠️ Recommended sensor for temperature tests: SG-SN-015** (Autoclave Temperature on SG-EQ-008 Autoclave Unit). This sensor is confirmed to resolve correctly via the Fabric Data Agent, returning the full hierarchy: Sensor → Equipment → Line → Plant. Other sensors (SG-SN-001, SG-SN-003, SG-SN-005) may have hierarchy resolution issues due to ontology relationship traversal limitations.

### KQL Table Schemas for Injection

| Table | Columns | Example |
|-------|---------|--------|
| SensorTelemetry | SensorId, Timestamp, Value, Unit, Quality | `SG-SN-001,2026-04-10T12:00:00Z,1250,Celsius,Good` |
| EquipmentStatus | EquipmentId, Timestamp, Status, RunHours, CycleCount | `SG-EQ-004,2026-04-10T12:00:00Z,Fault,8520.5,45230` |
| ProductionMetrics | LineId, Timestamp, OutputUnits, DefectRate, OEE | `SG-LN-001,2026-04-10T12:00:00Z,320,4.2,48.0` |

## Assumptions

- The 001-ontology-e2e deployment is complete (workspace, Lakehouse, Eventhouse, KQL tables, ontology, semantic model, data agent).
- The existing Fabric Data Agent (SG_ManufacturingAgent) is **published** — Foundry requires the Data Agent to be published to connect via the `fabric_dataagent_preview` tool.
- Fabric Operations Agent (preview) is enabled on the tenant — requires Fabric admin to enable the preview feature and Copilot/Azure OpenAI permissions.
- Azure AI Foundry is available and the user has permissions to create prompt agents. The Foundry project and Fabric workspace must be in the same tenant.
- A Foundry project connection of type "Microsoft Fabric" is created, linking to the Data Agent's workspace_id and artifact_id.
- Power Automate is available via the user's Microsoft 365 license for creating flows with the Fabric Activator connector.
- The Fabric Operations Agent Teams app is installed for recipients to receive proactive notifications.
- `config.json` at `ontologies/SaintGobain/config.json` already contains workspace, Eventhouse, KQL database, ontology, and data agent IDs.
- The `azure-ai-projects` SDK (Python) is available for Foundry Agent deployment.
- KQL tables contain data (either from sample ingestion or live simulator).
- Power Automate flow connection setup requires a one-time manual step (copy connection string from Fabric into the flow builder) — documented in quickstart.
- The Foundry project connection to the Fabric Data Agent requires a one-time manual setup in the Foundry portal (Connected Resources → Microsoft Fabric) — documented in quickstart.
