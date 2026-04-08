# Feature Specification: Fabric Operations Agent with Microsoft Foundry Integration

**Feature Branch**: `002-operations-agent`  
**Created**: 2026-04-08  
**Status**: Draft  
**Input**: Build a Fabric Operations Agent that monitors real-time KQL telemetry, detects operational anomalies, and triggers a Microsoft Foundry Agent for intelligent incident response.

## Architecture Overview

This feature adds an **Operations Agent** layer on top of the existing 001-ontology-e2e deployment. It introduces two new components:

1. **Real-Time Monitoring**: KQL-based anomaly detection queries run against 3 telemetry tables (SensorTelemetry, EquipmentStatus, ProductionMetrics) on a scheduled polling interval, detecting temperature exceedances, excessive downtime, OEE drops, fault statuses, and yield degradation.

2. **Intelligent Response Agent**: A Microsoft Foundry Agent receives anomaly alerts with full context (plant, equipment, severity, readings) and performs intelligent actions — querying the existing ontology for related equipment, generating corrective action recommendations, creating incident reports, and optionally sending notifications.

**Relationship to 001-ontology-e2e**: This feature is additive. It consumes data produced by the existing deployment (KQL telemetry tables, ontology entity relationships) but does not modify any existing resources.

```
┌─────────────────────────────────────────────────────────────┐
│                    Operations Agent Layer                    │
│                                                             │
│  KQL Tables ──► Activator Rules ──► Foundry Agent ──► Actions│
│  (telemetry)      (anomaly          (analyze,        (reports,│
│                   detection)         recommend)       notify) │
└─────────────┬───────────────────────────┬───────────────────┘
              │ reads                     │ queries
┌─────────────▼───────────────────────────▼───────────────────┐
│              Existing 001-ontology-e2e                       │
│  Eventhouse (KQL)  │  Ontology  │  Lakehouse  │  Sem Model  │
└─────────────────────────────────────────────────────────────┘
```

## User Scenarios & Testing

### User Story 1 — Configure Anomaly Detection Rules (Priority: P1)

As a manufacturing operations engineer, I can deploy a set of anomaly detection rules that continuously monitor the 4 KQL telemetry tables and fire alerts when operational thresholds are breached, so that problems are detected automatically without manual dashboard watching.

**Why this priority**: Without anomaly detection, there is nothing to trigger the Foundry Agent. This is the foundational data pipeline for the entire feature.

**Independent Test**: Deploy the monitoring rules, then ingest telemetry data that exceeds thresholds (e.g., temperature >1100°C). Verify that an alert event is generated within the configured evaluation window.

**Acceptance Scenarios**:

1. **Given** KQL tables exist with telemetry data, **When** I run the monitoring deployment script, **Then** anomaly detection rules are created for all 5 anomaly types (temperature, downtime, OEE, fault status, yield).
2. **Given** rules are deployed, **When** a SensorTelemetry row has Temperature >1100°C, **Then** the temperature anomaly rule fires within the evaluation window.
3. **Given** rules are deployed, **When** an EquipmentStatus row has RunHours exceeding downtime threshold, **Then** the downtime anomaly rule fires.
4. **Given** rules are deployed, **When** a ProductionMetrics row has OEE <0.75, **Then** the OEE anomaly rule fires.
5. **Given** rules are deployed, **When** an EquipmentStatus row has Status = "Fault" or "Maintenance", **Then** the equipment fault rule fires.
6. **Given** rules are deployed, **When** the calculated yield (1 − Defective/Produced) drops below the configured threshold, **Then** the yield anomaly rule fires.
7. **Given** rules are deployed, **When** telemetry values are within normal ranges, **Then** no false alerts are generated.
8. **Given** rules already exist, **When** I re-run the deployment script, **Then** rules are updated in place without duplication (idempotent).
9. **Given** rules are deployed, **Then** each rule evaluation enriches the alert payload with contextual data: EquipmentId, PlantId (resolved via ontology relationships), anomaly type, severity level, and the triggering metric value.

---

### User Story 2 — Deploy Foundry Agent with Ontology Tools (Priority: P1)

As a manufacturing operations engineer, I can deploy a Microsoft Foundry Agent that receives anomaly alerts and uses the existing ontology to analyze context, generate corrective actions, and create incident reports.

**Why this priority**: The Foundry Agent is the intelligent core. Without it, detected anomalies have no automated response. This must work independently — even if triggered manually.

**Independent Test**: Deploy the Foundry Agent, then invoke it directly (via HTTP or SDK) with a sample alert payload. Verify it returns a structured response with context analysis, recommended actions, and an incident report.

**Acceptance Scenarios**:

1. **Given** the ontology is deployed, **When** I run the Foundry Agent deployment script, **Then** an agent is created in Azure AI Foundry with tools for ontology querying and action execution.
2. **Given** the agent is deployed, **When** I invoke it with an alert payload `{"anomalyType": "temperature_exceedance", "equipmentId": "SG-EQ-001", "value": 1150, "threshold": 1100, "severity": "high"}`, **Then** the agent returns a structured response containing context analysis, recommended corrective actions, and an incident summary.
3. **Given** the agent receives an alert, **When** it queries the ontology for context, **Then** it resolves the equipment's parent line, parent plant, sibling equipment on the same line, and associated sensors.
4. **Given** the agent receives a "Fault" status alert, **Then** the recommended actions include checking related equipment on the same production line and verifying upstream/downstream sensor readings.
5. **Given** the agent is deployed, **Then** its system prompt includes the Saint-Gobain manufacturing domain context (plant names, equipment types, product lines) and the ontology relationship model (Plant→Line→Equipment→Sensor).
6. **Given** the agent is deployed, **Then** it has the following tool capabilities: query ontology entities, query ontology relationships, query time-series data, generate incident report.
7. **Given** the agent is deployed, **When** I invoke it with the same alert twice, **Then** it produces consistent analysis (deterministic for the same input context).
8. **Given** the agent already exists, **When** I re-run deployment, **Then** the agent definition is updated without creating a duplicate (idempotent).
9. **Given** the agent is deployed, **Then** the Foundry endpoint URL and agent ID are saved to `config.json` under a new `foundryAgent` section.

---

### User Story 3 — Connect Anomaly Detection to Foundry Agent (Priority: P1)

As a manufacturing operations engineer, I can have detected anomalies automatically trigger the Foundry Agent, so that the full monitoring-to-response pipeline works end-to-end without manual intervention.

**Why this priority**: This is the integration glue. Without it, stories 1 and 2 are isolated — anomalies are detected but not acted upon.

**Independent Test**: Ingest anomalous telemetry data into KQL. Verify that the anomaly rule fires, the trigger mechanism invokes the Foundry Agent, and the agent produces a response.

**Acceptance Scenarios**:

1. **Given** anomaly rules and Foundry Agent are deployed, **When** I run the trigger integration deployment, **Then** a Fabric Data Pipeline with Notebook is configured to poll for anomalies and invoke the Foundry Agent.
2. **Given** the trigger is configured, **When** a temperature anomaly is detected in the next polling cycle, **Then** the Foundry Agent is invoked with the full alert context payload.
3. **Given** the trigger is configured, **When** multiple anomalies fire simultaneously (e.g., temperature AND fault status on the same equipment), **Then** each anomaly triggers a separate Foundry Agent invocation.
4. **Given** the Foundry Agent is unreachable (e.g., endpoint down), **When** an anomaly fires, **Then** the trigger mechanism retries up to 3 times with exponential backoff and logs the failure.
5. **Given** the end-to-end pipeline is deployed, **When** I ingest a SensorTelemetry row with Temperature=1200°C, **Then** the full chain executes: detection → trigger → agent analysis → structured response.
6. **Given** the pipeline is running, **Then** all trigger invocations are logged with timestamp, anomaly type, equipment ID, and agent response status.

---

### User Story 4 — Configure Alert Thresholds (Priority: P2)

As a manufacturing operations engineer, I can configure anomaly detection thresholds in `config.json` so that different deployment environments can use different sensitivity levels without modifying code.

**Why this priority**: Configurable thresholds enable reuse across environments and easy tuning, but the feature works with hardcoded defaults if this is not implemented.

**Independent Test**: Modify threshold values in `config.json`, re-deploy rules, and verify the new thresholds are applied.

**Acceptance Scenarios**:

1. **Given** `config.json` has a `monitoring.thresholds` section, **When** I deploy monitoring rules, **Then** the rules use the configured threshold values.
2. **Given** thresholds are configured as `{"temperature_max": 1050, "downtime_max_minutes": 120, "oee_min": 0.80, "yield_min": 0.90}`, **When** a temperature of 1060°C is ingested, **Then** the temperature rule fires (using the configured 1050 threshold, not the default 1100).
3. **Given** `config.json` does not have a `monitoring.thresholds` section, **When** I deploy rules, **Then** sensible defaults are used: temperature_max=1100, downtime_max_minutes=150, oee_min=0.75, yield_min=0.85.
4. **Given** threshold configuration, **Then** the following thresholds are configurable: `temperature_max`, `downtime_max_minutes`, `oee_min`, `yield_min`, `fault_statuses` (list of status strings).

---

### User Story 5 — Foundry Agent Notifications (Priority: P3)

As a plant manager, I can receive notifications (Teams message or email) when the Foundry Agent processes a high-severity anomaly, so that critical issues are escalated to people who can act.

**Why this priority**: Notifications add communication value but the core detection-analysis pipeline works without them. This can be added after the core is proven.

**Independent Test**: Deploy with notifications enabled, trigger a high-severity anomaly, and verify a Teams/email message is delivered.

**Acceptance Scenarios**:

1. **Given** notifications are enabled in config, **When** the Foundry Agent processes a "high" severity anomaly, **Then** a notification is sent to the configured channel.
2. **Given** notifications are enabled, **When** a "low" severity anomaly is processed, **Then** no notification is sent (only high and critical trigger notifications).
3. **Given** notification delivery fails, **Then** the failure is logged but does not block the agent's response pipeline.
4. **Given** notifications are not configured, **Then** the feature works normally without attempting to send notifications.

---

### User Story 6 — Incident Report Persistence (Priority: P3)

As an operations manager, I can review historical incident reports generated by the Foundry Agent, so that I have an audit trail of anomalies and the recommended actions taken.

**Why this priority**: Persistence enables historical analysis but the agent provides value even without it (by returning reports in real-time).

**Independent Test**: Trigger multiple anomalies, then query the incident store and verify all reports are retrievable with correct metadata.

**Acceptance Scenarios**:

1. **Given** incident persistence is enabled, **When** the Foundry Agent generates an incident report, **Then** the report is saved to the Lakehouse as a Delta table row.
2. **Given** reports are persisted, **Then** each report includes: incident ID, timestamp, anomaly type, severity, equipment ID, plant ID, agent analysis, recommended actions, and resolution status.
3. **Given** multiple incidents are persisted, **When** I query the incident table, **Then** reports are ordered by timestamp and filterable by severity, plant, and anomaly type.

---

### Edge Cases

- What happens when the Foundry Agent endpoint is unavailable? → Trigger mechanism retries 3 times with exponential backoff, then logs the failure. Anomaly detection continues independently.
- What happens when two anomalies fire for the same equipment within seconds? → Each anomaly triggers a separate agent invocation. The agent should deduplicate based on equipment + anomaly type + time window in its analysis.
- What happens when the ontology is not deployed (no context available)? → The Foundry Agent operates in degraded mode — it still processes the alert and generates basic recommendations, but cannot resolve equipment hierarchy or sibling relationships.
- What happens when KQL tables have no data (empty Eventhouse)? → Anomaly rules have nothing to evaluate — no false positives are generated. Deployment itself succeeds even with empty tables.
- What happens when `config.json` has invalid threshold values (e.g., negative temperature)? → Deployment script validates thresholds before creating rules and fails with a descriptive error.
- What happens when the Foundry Agent exceeds its token limit on a complex alert? → Agent truncates historical context but always includes the current alert data and immediate equipment hierarchy.
- What happens when Fabric capacity is paused? → Activator rules stop evaluating. When capacity resumes, rules resume from the current point — no backfill of missed windows.
- What happens when both the sample ingested data AND the live simulator are producing data? → Both data sources coexist in the same KQL tables. Anomaly rules evaluate all rows regardless of source.

## Requirements

### Functional Requirements

#### Anomaly Detection (Monitoring Layer)

- **FR-001**: System MUST monitor 3 KQL telemetry tables (SensorTelemetry, EquipmentStatus, ProductionMetrics) for anomalous conditions using scheduled KQL anomaly detection queries executed via a Fabric Data Pipeline.
- **FR-002**: System MUST detect 5 anomaly types: temperature exceedance (>threshold), excessive downtime (>threshold minutes), OEE below target (<threshold), equipment fault/maintenance status, and production yield below threshold.
- **FR-003**: Each anomaly detection rule MUST enrich its alert payload with: equipment ID, resolved plant ID, anomaly type, severity level (low/medium/high/critical), triggering metric value, and threshold that was breached.
- **FR-004**: Anomaly detection MUST work with both pre-ingested sample data and live telemetry simulator data.

#### Foundry Agent (Intelligent Response)

- **FR-005**: System MUST deploy a Microsoft Foundry Agent in Azure AI Foundry with a system prompt containing Saint-Gobain manufacturing domain context and the ontology relationship model.
- **FR-006**: The Foundry Agent MUST have 3 function-calling tools: `query_ontology` (entity lookup + relationship traversal), `query_telemetry` (KQL time-series queries), and `get_equipment_context` (multi-hop hierarchy resolution). Incident report generation is handled by the agent's natural language output, parsed by the trigger script.
- **FR-007**: The Foundry Agent MUST accept an alert payload and return a structured response containing: context analysis (what happened, where, affected hierarchy), recommended corrective actions (ordered by priority), and an incident summary.
- **FR-008**: The Foundry Agent MUST be able to query the existing ontology (deployed in 001) to resolve equipment relationships — parent line, parent plant, sibling equipment, and associated sensors.

#### Integration (Trigger Pipeline)

- **FR-009**: System MUST connect anomaly detection output to Foundry Agent input via a Fabric Data Pipeline that runs a Notebook on a scheduled polling interval (default: 5 minutes).
- **FR-010**: The trigger mechanism MUST invoke the Foundry Agent within one polling interval plus agent execution time (default: ~7 minutes worst case).
- **FR-011**: The trigger mechanism MUST retry failed invocations up to 3 times with exponential backoff.
- **FR-012**: All trigger invocations MUST be logged with timestamp, anomaly type, equipment ID, and response status.

#### Configuration

- **FR-013**: Alert thresholds MUST be configurable via `config.json` under a `monitoring` section, with sensible defaults when not specified.
- **FR-014**: Foundry Agent endpoint URL and agent ID MUST be stored in `config.json` under a `foundryAgent` section.
- **FR-015**: Notification channels (Teams webhook URL, email addresses) MUST be configurable in `config.json` under a `notifications` section.

#### Deployment

- **FR-016**: All deployment scripts MUST follow existing patterns: Python scripts for API calls, PowerShell wrappers for orchestration, `DefaultAzureCredential`/`az account get-access-token` for authentication.
- **FR-017**: Deployment MUST NOT modify any existing 001-ontology-e2e resources (Lakehouse tables, KQL tables, ontology definition, semantic model, data agent).
- **FR-018**: All deployment scripts MUST be idempotent — safe to re-run without creating duplicate resources.

### Key Entities

- **AnomalyRule**: Defines a monitoring condition — target KQL table, field to watch, operator, threshold, severity level, evaluation window.
- **AlertPayload**: The data packet sent when an anomaly fires — anomaly type, equipment ID, plant ID, triggering value, threshold, severity, timestamp.
- **IncidentReport**: The Foundry Agent's structured output — incident ID, context analysis, recommended actions, severity, affected equipment hierarchy.
- **FoundryAgent**: The AI agent configuration — system prompt, available tools, endpoint URL, agent ID.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Anomaly detection rules fire within the configured evaluation window when threshold-breaching data is ingested into KQL tables.
- **SC-002**: Foundry Agent produces a structured response (context analysis + corrective actions + incident summary) for 100% of received alert payloads.
- **SC-003**: End-to-end pipeline (anomaly detection → agent invocation → response) completes within one polling interval plus agent execution time (~7 minutes worst case with 5-minute poll).
- **SC-004**: Zero false positives generated when all telemetry values are within normal operating ranges during a 24-hour test period.
- **SC-005**: Re-running the full deployment on an existing environment completes without errors (idempotent).
- **SC-006**: The Foundry Agent correctly resolves equipment hierarchy (equipment → line → plant) for all 5 plants in the ontology when queried via alert context.
- **SC-007**: All deployment steps complete successfully from a single orchestrator script invocation.

## Assumptions

- The 001-ontology-e2e deployment is complete and operational (workspace, Lakehouse, Eventhouse, KQL tables, ontology, semantic model, data agent all exist).
- Azure AI Foundry (Microsoft Foundry) is available in the same region as the Fabric workspace, and the user has permissions to create agents.
- Fabric Activator (Reflex) is available on the target Fabric capacity for anomaly rule evaluation (if Activator is not available, Eventstream-based detection is the fallback).
- The existing ontology's GQL API supports querying entity relationships programmatically from the Foundry Agent tools.
- `config.json` at `ontologies/SaintGobain/config.json` already contains workspace, Lakehouse, Eventhouse, KQL database, and ontology IDs from the 001 deployment.
- Python `azure-ai-projects` or equivalent Foundry SDK is available for agent deployment.
- KQL tables already contain data (either from sample ingestion or the live simulator) — the monitoring layer evaluates existing data, it does not ingest new data.
- Notification delivery (Teams, email) depends on external webhook/SMTP configuration provided by the user and is not provisioned by these scripts.
